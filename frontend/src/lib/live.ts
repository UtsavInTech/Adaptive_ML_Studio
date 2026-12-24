/** Live run store: one SSE connection, frame-batched notifications.
 *
 * Messages mutate arrays in place and bump a version counter; components subscribe to the version
 * through useSyncExternalStore, so a burst of updates causes at most one render per frame.
 * On (re)connect the full state is fetched from /api/live/state, so nothing is lost if a message
 * is dropped for a slow client.
 */

import { useSyncExternalStore } from "react";

import type { WatchState } from "../watch/story";
import { api, watchActions, type BlockRecord, type EngineBlock, type EventRecord, type Extras, type JobProgress,
  type Lifecycle, type LiveSnapshot, type ResourceSample } from "./api";

const MAX_BLOCKS = 4000;
const MAX_EVENTS = 2000;

export type Connection = "connecting" | "live" | "offline";

export type LiveStore = {
  connection: Connection;
  active: boolean;
  name: string | null;
  config: any | null;
  status: { lifecycle: Lifecycle; sample: number; total: number };
  blocks: Record<string, BlockRecord[]>;
  engine: EngineBlock[];
  events: EventRecord[];
  resources: ResourceSample[];
  extras: Extras | null;
  final: LiveSnapshot["final"];
  error: LiveSnapshot["error"];
  job: JobProgress | null;
  /** The live detector on this laptop's own traffic. Not part of a replay, so a new replay leaves it alone. */
  watch: WatchState;
};

const empty = (): Omit<LiveStore, "watch"> => ({
  connection: "connecting",
  active: false,
  name: null,
  config: null,
  status: { lifecycle: "starting", sample: 0, total: 0 },
  blocks: {},
  engine: [],
  events: [],
  resources: [],
  extras: null,
  final: null,
  error: null,
  job: null,
});

export const store: LiveStore = { ...empty(), watch: { phase: "idle", message: null } };

let version = 0;
let frame = 0;
const listeners = new Set<() => void>();
let source: EventSource | null = null;
let refs = 0;

function bump() {
  if (frame) return;
  frame = requestAnimationFrame(() => {
    frame = 0;
    version += 1;
    listeners.forEach((l) => l());
  });
}

function reset(next: Partial<LiveStore>) {
  Object.assign(store, empty(), next);
}

function trim<T>(list: T[], max: number) {
  if (list.length > max) list.splice(0, list.length - max);
}

export function applyMessage(message: any) {
  switch (message.type) {
    case "run_started":
      reset({ connection: store.connection, active: true, name: message.name, config: message.config });
      break;
    case "status":
      store.status = { lifecycle: message.lifecycle, sample: message.sample, total: message.total };
      break;
    case "blocks":
      for (const [method, records] of Object.entries(message.blocks as Record<string, BlockRecord[]>)) {
        const list = (store.blocks[method] ??= []);
        list.push(...records);
        trim(list, MAX_BLOCKS);
      }
      store.engine.push(...(message.engine as EngineBlock[]));
      trim(store.engine, MAX_BLOCKS);
      if (message.engine.length) {
        const last = message.engine[message.engine.length - 1];
        store.status = { ...store.status, sample: last.start + last.n };
      }
      break;
    case "events":
      store.events.push(...(message.events as EventRecord[]));
      trim(store.events, MAX_EVENTS);
      break;
    case "extras":
      store.extras = message;
      break;
    case "resources":
      store.resources.push(message);
      break;
    case "final":
      store.final = message;
      store.active = false;
      break;
    case "error":
      store.error = message;
      store.active = false;
      store.status = { ...store.status, lifecycle: "error" };
      break;
    case "experiment_progress":
      store.job = message;
      break;
    case "watch":
      store.watch = { ...store.watch, ...message.watch };
      break;
    default:
      return;
  }
  bump();
}

export function applySnapshot(snapshot: LiveSnapshot | { active: false }) {
  if (!("config" in snapshot)) {
    reset({ connection: store.connection, job: store.job });
  } else {
    reset({
      connection: store.connection,
      job: store.job,
      active: snapshot.active,
      name: snapshot.name,
      config: snapshot.config,
      status: snapshot.status,
      blocks: snapshot.blocks,
      engine: snapshot.engine,
      events: snapshot.events,
      resources: snapshot.resources,
      extras: snapshot.extras,
      final: snapshot.final,
      error: snapshot.error,
    });
  }
  bump();
}

async function resync() {
  try {
    store.watch = await watchActions.state();
    applySnapshot(await api.liveState());
    store.job = (await api.job()).progress;
    bump();
  } catch {
    /* the next reconnect retries */
  }
}

const RECONNECT_MS = 2000;
/** The server sends something at least every 4 seconds. Nothing for this long means it is gone, even if
 *  the browser still thinks the connection is open. */
export const SILENCE_MS = 12_000;
let heard = 0;
let watchdog = 0;

export const isSilent = (last: number, now: number): boolean => now - last > SILENCE_MS;

function connect() {
  source = new EventSource("/api/live/stream");
  heard = Date.now();
  watchdog ||= window.setInterval(() => {
    if (source && source.readyState !== EventSource.CLOSED && isSilent(heard, Date.now())) {
      source.close();
      store.connection = "offline";
      bump();
      connect();
    }
  }, 3000);
  for (const type of ["hello", "ping"]) source.addEventListener(type, () => { heard = Date.now(); });
  source.onopen = () => {
    heard = Date.now();
    store.connection = "live";
    void resync();
    bump();
  };
  source.onerror = (event) => {
    // A failed run is announced as an SSE message of type "error", which arrives here too. Only an
    // event without data is the connection itself failing.
    if (event instanceof MessageEvent) return;
    store.connection = "offline";
    bump();
    // The browser retries a dropped connection by itself, but not one refused with an HTTP error
    // (the dev proxy answers 502 while the backend is still starting, or restarting). In that case
    // the source is closed for good, so open a new one; otherwise the page would say "reconnecting"
    // for ever and never hear about a run again.
    const failed = source;
    if (failed && failed.readyState === EventSource.CLOSED) {
      failed.close();
      window.setTimeout(() => {
        if (source === failed) connect();
      }, RECONNECT_MS);
    }
  };
  for (const type of ["run_started", "status", "blocks", "events", "extras", "resources", "final", "error", "experiment_progress", "watch"]) {
    source.addEventListener(type, (e) => {
      heard = Date.now();
      const { data } = (e as MessageEvent) ?? {};
      // A keep-alive or an empty frame is not an error. A malformed one must not throw out of the
      // handler either: the stream keeps running and the next resync restores the true state.
      if (typeof data !== "string" || data === "") return;
      try {
        applyMessage(JSON.parse(data));
      } catch {
        /* ignored deliberately; see above */
      }
    });
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  if (refs++ === 0 && !source) connect();
  return () => {
    listeners.delete(listener);
    refs -= 1;
  };
}

/** Subscribe to live updates; returns a version that changes at most once per frame. */
export function useLive(): number {
  return useSyncExternalStore(subscribe, () => version, () => version);
}

export const liveActions = {
  refresh: resync,
  async start(body: { preset?: string; profile?: string; config?: unknown; name?: string }) {
    reset({ connection: store.connection, active: true });
    bump();
    await api.startLive(body);
    await resync();
  },
  command: (command: "pause" | "resume" | "stop" | "inject-drift", body?: unknown) => api.liveCommand(command, body),
};
