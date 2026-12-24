/** Two detectors, the same live traffic, one row each: the last three minutes, one column a second.
 *  The marks are those of the Replay page: up, attacks caught; down, mistakes. New here is the light
 *  blue: connections ours has noticed and is asking about. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";

import { useTheme } from "../lib/theme";
import { count, percent, type Lanes as LaneData, type WatchEvent, type WatchState } from "./story";

export const SHOWN_S = 180;
/** An event is 25 seconds wide, which is room for one short word or two. */
const SHORT: Record<string, string> = { scan: "Port scan", guess: "Passwords", flood: "Flood", backup: "Backup" };
const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function draw(canvas: HTMLCanvasElement, lanes: LaneData, who: "ours" | "once") {
  const ratio = window.devicePixelRatio || 1;
  const W = (canvas.width = Math.max(1, Math.round(canvas.clientWidth * ratio)));
  const H = (canvas.height = Math.max(1, Math.round(canvas.clientHeight * ratio)));
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const middle = Math.round(H / 2), unit = middle - ratio;
  const colors = { caught: css(who === "ours" ? "--ours" : "--once"), missed: css("--missed"), wrong: css("--false") };
  const tall = (part: number, all: number) => (part > 0 ? Math.max((part / all) * unit, 3 * ratio) : 0);
  const n = lanes.normal.length;
  for (let i = 0; i < n; i++) {
    const all = lanes.normal[i] + lanes.attacks[i];
    if (!all) continue;
    const x = Math.round((i / SHOWN_S) * W), w = Math.max(1, Math.round(((i + 1) / SHOWN_S) * W) - x);
    const caught = tall(lanes[`${who}_caught`][i], all), missed = tall(lanes[`${who}_missed`][i], all), wrong = tall(lanes[`${who}_false`][i], all);
    ctx.fillStyle = colors.caught;
    ctx.fillRect(x, middle - caught, w, caught);
    if (who === "ours") {
      const asking = tall(lanes.ours_asking[i], all);
      ctx.globalAlpha = 0.35;
      ctx.fillRect(x, middle - caught - asking, w, asking);
      ctx.globalAlpha = 1;
    }
    ctx.fillStyle = colors.missed;
    ctx.fillRect(x, middle, w, missed);
    ctx.fillStyle = colors.wrong;
    ctx.fillRect(x, middle + missed, w, wrong);
  }
}

function Row({ lanes, who, label }: { lanes: LaneData; who: "ours" | "once"; label: string }) {
  const box = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null);
  const [width, setWidth] = useState(0);
  const { resolved } = useTheme();
  useLayoutEffect(() => {
    const element = box.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.round(entry.contentRect.width)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    if (canvas.current && width) draw(canvas.current, lanes, who);
  }, [lanes, who, width, resolved]);
  return <div className="lane-plot" ref={box} role="img" aria-label={label}><canvas ref={canvas} /></div>;
}

/** How hard ours worked in each second: the darker, the more. */
function drawEffort(canvas: HTMLCanvasElement, lanes: LaneData) {
  const ratio = window.devicePixelRatio || 1;
  const W = (canvas.width = Math.max(1, Math.round(canvas.clientWidth * ratio)));
  const H = (canvas.height = Math.max(1, Math.round(canvas.clientHeight * ratio)));
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.fillStyle = css("--ours");
  for (let i = 0; i < lanes.normal.length; i++) {
    const [low, medium, full] = [lanes.effort_low[i], lanes.effort_medium[i], lanes.effort_full[i]];
    const all = low + medium + full;
    if (!all) continue;
    const x = Math.round((i / SHOWN_S) * W), w = Math.max(1, Math.round(((i + 1) / SHOWN_S) * W) - x);
    ctx.globalAlpha = (0.16 * low + 0.5 * medium + full) / all;
    ctx.fillRect(x, 0, w, H);
  }
}

function Effort({ lanes, label }: { lanes: LaneData; label: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { resolved } = useTheme();
  useEffect(() => { if (canvas.current) drawEffort(canvas.current, lanes); }, [lanes, resolved]);
  return <div className="effort-strip" role="img" aria-label={label}><canvas ref={canvas} /></div>;
}

/** What went on, above the rows: where the learning ended and when each practice event ran. */
function Events({ state, from, now }: { state: WatchState; from: number; now: number }) {
  const at = (t: number) => `${Math.min(100, Math.max(0, ((t - from) / SHOWN_S) * 100))}%`;
  const learned = state.learned_at ?? now;
  const span = (e: WatchEvent) => ({ left: at(e.from), width: `calc(${at(e.to ?? now)} - ${at(e.from)})` });
  return (
    <div className="watch-events" aria-hidden="true">
      {learned > from && <span className="learning" style={{ left: 0, width: at(learned) }}>{learned - from > 25 && "Learning"}</span>}
      {(state.events ?? []).filter((e) => (e.to ?? now) > from).map((e) => (
        <span key={e.id} className={`${e.attack ? "attack" : "harmless"}${e.to === null ? " now" : ""}`} style={span(e)}>{SHORT[e.kind] ?? e.name}</span>
      ))}
    </div>
  );
}

/** What the marks mean. The same four, wherever these rows appear. */
export function LanesKey() {
  return (
    <ul className="stage-key live-key">
      <li><i className="up" />Up: attacks caught</li>
      <li><i className="asking" />Light blue: ours has noticed and is asking</li>
      <li><i className="missed" />Down, red: attacks missed</li>
      <li><i className="false" />Down, amber: false alarms</li>
      <li><i className="effort" />Its effort: the darker, the harder it works</li>
    </ul>
  );
}

export default function Lanes({ state }: { state: WatchState }) {
  const lanes = state.lanes, t = state.totals;
  if (!lanes || !t) return null;
  const now = state.now ?? 0, from = lanes.from;
  const effort = t.effort_low + t.effort_medium + t.effort_full;
  const rows = [
    { who: "once" as const, name: "Learn once", said: "A deep network that studied 2.1 million recorded connections, then stopped", caught: t.once_caught, missed: t.once_missed, wrong: t.once_false, asking: 0 },
    { who: "ours" as const, name: "Ours", said: "A network of the same size. It started from nothing here, and learns from your answers", caught: t.ours_caught, missed: t.ours_missed, wrong: t.ours_false, asking: t.ours_asking },
  ];
  // Whole minutes since the start, so the marks move with the picture.
  const minutes = [0, 1, 2, 3].map((k) => (Math.ceil(from / 60) + k) * 60).filter((s) => s <= from + SHOWN_S);
  return (
    <div className="stage watch-stage">
      <Events state={state} from={from} now={now} />
      {rows.map((r) => (
        <div className={`lane ${r.who === "ours" ? "effort" : "static"}`} key={r.who}>
          <div className="lane-name"><strong>{r.name}</strong><span>{r.said}</span></div>
          <div className="lane-watch">
            <Row lanes={lanes} who={r.who} label={`${r.name}: caught ${count(r.caught)} of ${count(t.attacks)} attack connections, missed ${count(r.missed)}, ${count(r.wrong)} false alarms`} />
          </div>
          <div className="lane-score">
            <strong>{percent(r.caught, t.attacks)} <small>caught</small></strong>
            {r.asking > 0 && <span>{count(r.asking)} asked about</span>}
            <span>{count(r.missed)} missed</span>
            <span>{count(r.wrong)} false {r.wrong === 1 ? "alarm" : "alarms"}</span>
          </div>
        </div>
      ))}
      {effort > 0 && (
        <div className="lane work">
          <div className="lane-name"><strong>Its effort</strong></div>
          <div className="lane-watch"><Effort lanes={lanes} label={`Ours worked at full effort on ${percent(t.effort_full, effort)} of the connections and at low effort on ${percent(t.effort_low, effort)}`} /></div>
          <div className="lane-score"><span>{percent(t.effort_low, effort)} low</span><span>{percent(t.effort_full, effort)} full</span></div>
        </div>
      )}
      <div className="stage-time"><div className="stage-ticks" aria-hidden="true">{minutes.map((s) => <span key={s} style={{ left: `${((s - from) / SHOWN_S) * 100}%` }}>{s === 0 ? "Start" : `${s / 60} min`}</span>)}</div></div>
    </div>
  );
}
