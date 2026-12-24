/** The recorded afternoon's logic: what each detector had caught, missed and spent by any moment of the run,
 *  and the sentences that describe it. Pure functions over counts per block of connections, so the
 *  live run and the recording are shown by the same code and every sentence follows the numbers. */

import type { BlockRecord } from "../lib/api";

export const DETECTORS = ["static", "incremental", "effort"] as const;
export type Detector = (typeof DETECTORS)[number];

/** Per block of connections after the learning stretch: attacks caught, attacks missed, normal
 *  connections wrongly flagged, and mean computing time per connection (µs). */
export type Track = { tp: number[]; fn: number[]; fp: number[]; us: number[] };
export type Tracks = Record<Detector, Track>;

export type Phase = { key: "known" | "quiet" | "new"; from: number; to: number; attack: string | null };

export type DemoFile = {
  name: string;
  date: string;
  config: { evaluation: { warmup: number; block_size: number }; stream: { length: number }; [key: string]: unknown };
  dataset_sha256: string;
  phases: Phase[];
  /** [row, local time "HH:MM:SS"], ordered by row. */
  clock: [number, string][];
  recorded: { utc: string; computer: string; os: string };
  tracks: Tracks;
};

export const emptyTracks = (): Tracks => ({
  static: { tp: [], fn: [], fp: [], us: [] },
  incremental: { tp: [], fn: [], fp: [], us: [] },
  effort: { tp: [], fn: [], fp: [], us: [] },
});

/** The live run's blocks in the shape the page draws. Learning rows are not scored, so they are left out. */
export function tracksFromBlocks(blocks: Record<string, BlockRecord[]>, warmup: number): Tracks {
  const out = emptyTracks();
  for (const detector of DETECTORS) {
    for (const b of blocks[detector] ?? []) {
      if (b.start < warmup) continue;
      const track = out[detector];
      track.tp.push(b.tp);
      track.fn.push(b.fn);
      track.fp.push(b.fp);
      track.us.push(b.service_mean_ns / 1000);
    }
  }
  return out;
}

/** Blocks that every detector has finished. */
export const blocksReady = (tracks: Tracks): number => Math.min(...DETECTORS.map((d) => tracks[d].tp.length));

export type Totals = { caught: number; missed: number; falseAlarms: number; attacks: number; us: number | null };

/** Counts over blocks [from, to). */
export function totals(track: Track, from: number, to: number): Totals {
  let caught = 0, missed = 0, falseAlarms = 0, us = 0;
  const end = Math.min(to, track.tp.length);
  const start = Math.max(0, from);
  for (let i = start; i < end; i++) {
    caught += track.tp[i];
    missed += track.fn[i];
    falseAlarms += track.fp[i];
    us += track.us[i];
  }
  const n = end - start;
  return { caught, missed, falseAlarms, attacks: caught + missed, us: n > 0 ? us / n : null };
}

/** Mean of the last `size` blocks at each block, so one slow connection does not look like a trend. */
export function smooth(values: number[], size: number): number[] {
  const out: number[] = [];
  let sum = 0;
  for (let i = 0; i < values.length; i++) {
    sum += values[i];
    if (i >= size) sum -= values[i - size];
    out.push(sum / Math.min(i + 1, size));
  }
  return out;
}

export type Stretch = Phase & { first: number; end: number };

/** The phases in whole blocks. A block that holds both an attack's edge and normal traffic goes to the
 *  attack, so the stretch of normal traffic holds no attack at all. */
export function stretches(demo: Pick<DemoFile, "phases" | "config">): Stretch[] {
  const { warmup, block_size: size } = demo.config.evaluation;
  const edge = (i: number): number => {
    const at = (demo.phases[i].from - warmup) / size;
    return demo.phases[i].attack ? Math.floor(at) : Math.ceil(at);
  };
  const last = (demo.config.stream.length - warmup) / size;
  return demo.phases.map((phase, i) => ({ ...phase, first: edge(i), end: i + 1 < demo.phases.length ? edge(i + 1) : last }));
}

/** The stretch the newest of `shown` blocks belongs to. */
export const stretchAt = (all: Stretch[], shown: number): Stretch =>
  all.find((s) => shown > s.first && shown <= s.end) ?? all[shown <= 0 ? 0 : all.length - 1];

/** The recorded time of day at a row, "15:56". */
export function clockAt(clock: [number, string][], row: number): string {
  let time = clock[0]?.[1] ?? "";
  for (const [at, value] of clock) {
    if (at > row) break;
    time = value;
  }
  return time.slice(0, 5);
}

export const share = (part: number, whole: number): number | null => (whole > 0 ? part / whole : null);

/** 0.9958 → "99.6%". Never rounds a miss away: 100% is only said when nothing was missed. */
export function percent(value: number | null): string {
  if (value == null) return "—";
  const text = (value * 100).toFixed(1);
  return `${value < 1 && text === "100.0" ? "99.9" : text.replace(/\.0$/, "")}%`;
}

const count = (value: number): string => Math.round(value).toLocaleString("en-US");
const micro = (value: number | null): string => (value == null ? "—" : `${Math.round(value)} µs`);

/** "42% less computing time than", from the measured averages. */
export function timeWords(ours: number, other: number): string {
  const saved = 1 - ours / other;
  if (Math.abs(saved) < 0.03) return "about the same computing time as";
  return saved > 0 ? `${Math.round(saved * 100)}% less computing time than` : `${Math.round(-saved * 100)}% more computing time than`;
}

export type Story = { title: string; text: string };

export function learningStory(rows: number): Story {
  return {
    title: "First, all three learn",
    text: `They learn from the same ${count(rows)} connections. A real attack is going on in them: a port scan, where someone tries every door of a network.`,
  };
}

/** What is happening now, in two sentences. `shown` is the number of blocks played so far. */
export function story(demo: DemoFile, tracks: Tracks, shown: number): Story {
  const phase = stretchAt(stretches(demo), shown);
  const from = phase.first;
  const now = (d: Detector) => totals(tracks[d], from, shown);
  const once = now("static"), all = now("incremental"), ours = now("effort");

  if (phase.key === "known") {
    const every = [once, all, ours].every((t) => t.attacks === 0 || t.caught / t.attacks >= 0.95);
    return {
      title: "An attack they all know",
      text: `The port scan goes on. ${every ? "All three have learned it, so all three catch it." : "All three have learned it."} From here on, the first model stops learning.`,
    };
  }
  if (phase.key === "quiet") {
    const eased = ours.us != null && all.us != null && shown - from >= 10 && ours.us < all.us * 0.9;
    return {
      title: "Normal traffic",
      text: eased
        ? `The scan is over and there is little new to learn. Ours eases off to ${micro(ours.us)} per connection. Learning from everything still takes ${micro(all.us)}.`
        : "The scan is over. There is little new to learn.",
    };
  }
  const opening = `${clockAt(demo.clock, phase.from)}. A DDoS begins: a flood of connections meant to knock a server over. None of the three has seen one.`;
  if (once.attacks < 500) return { title: "Concept drift: a new attack begins", text: opening };
  return {
    title: "Concept drift: a new attack",
    text: `The model that stopped learning has missed ${count(once.missed)} of ${count(once.attacks)} attack connections. Ours has missed ${count(ours.missed)}.`,
  };
}

/** The result once every block has been shown. */
export function verdict(demo: DemoFile, tracks: Tracks): Story {
  const end = blocksReady(tracks);
  const from = stretches(demo).find((s) => s.key === "new")!.first;
  const once = totals(tracks.static, from, end);
  const all = totals(tracks.incremental, 0, end), ours = totals(tracks.effort, 0, end), oursNew = totals(tracks.effort, from, end);
  const missed = share(once.missed, once.attacks);
  return {
    title: `Ours caught ${percent(share(ours.caught, ours.attacks))} of the attacks`,
    text: `It used ${timeWords(ours.us ?? 1, all.us ?? 1)} learning from everything. Of the new attack, the model that had stopped learning missed ${count(once.missed)} connections (${percent(missed)}). Ours missed ${count(oursNew.missed)}.`,
  };
}
