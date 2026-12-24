/** Three detectors, the same traffic, one row each. Up: attacks caught, in the detector's own colour.
 *  Down: mistakes, red for a missed attack and amber for a false alarm. Underneath, the computing time
 *  each one spent per connection.
 *
 *  Everything measured so far is drawn once per update and uncovered from the left by one CSS variable
 *  (`--shown`), so playing the run costs almost nothing. */

import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from "react";

import { APPROACHES } from "../lib/names";
import { useTheme } from "../lib/theme";
import { DETECTORS, blocksReady, clockAt, percent, share, smooth, stretches, totals, type DemoFile, type Detector, type Track, type Tracks } from "./replay";

const COLOR: Record<Detector, string> = { static: "--once", incremental: "--all", effort: "--ours" };
const SMOOTH = 10;

const count = (value: number) => value.toLocaleString("en-US");
const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

/** The element's width in CSS pixels, kept up to date. */
function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;
    setWidth(element.clientWidth);
    const observer = new ResizeObserver(([entry]) => setWidth(Math.round(entry.contentRect.width)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}

function drawLane(canvas: HTMLCanvasElement, track: Track, total: number, block: number, color: string) {
  const ratio = window.devicePixelRatio || 1;
  const W = (canvas.width = Math.max(1, Math.round(canvas.clientWidth * ratio)));
  const H = (canvas.height = Math.max(1, Math.round(canvas.clientHeight * ratio)));
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const middle = Math.round(H / 2);
  const unit = middle - ratio;
  const [caughtColor, missedColor, falseColor] = [css(color), css("--missed"), css("--false")];
  // A single mistake in a hundred connections must still be visible.
  const tall = (value: number) => (value > 0 ? Math.max(value * unit, 3 * ratio) : 0);
  for (let x = 0; x < W; x++) {
    const from = Math.floor((x / W) * total);
    if (from >= track.tp.length) break;
    const to = Math.min(track.tp.length, Math.max(from + 1, Math.ceil(((x + 1) / W) * total)));
    let caught = 0, missed = 0, wrong = 0;
    for (let i = from; i < to; i++) {
      caught += track.tp[i];
      missed += track.fn[i];
      wrong += track.fp[i];
    }
    const all = (to - from) * block;
    const up = tall(caught / all), down = tall(missed / all), alarm = tall(wrong / all);
    ctx.fillStyle = caughtColor;
    ctx.fillRect(x, middle - up, 1, up);
    ctx.fillStyle = missedColor;
    ctx.fillRect(x, middle, 1, down);
    ctx.fillStyle = falseColor;
    ctx.fillRect(x, middle + down, 1, alarm);
  }
}

function Lane({ track, total, block, color, label }: { track: Track; total: number; block: number; color: string; label: string }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const canvas = useRef<HTMLCanvasElement>(null);
  const { resolved } = useTheme();
  useEffect(() => {
    if (canvas.current && width) drawLane(canvas.current, track, total, block, color);
  }, [track, total, block, color, width, resolved]);
  return (
    <div className="lane-plot" ref={ref} role="img" aria-label={label}>
      <canvas ref={canvas} className="uncover" />
    </div>
  );
}

const WORK_HEIGHT = 92;

function Work({ tracks, total }: { tracks: Tracks; total: number }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const ready = blocksReady(tracks);
  const { paths, top } = useMemo(() => {
    const lines = DETECTORS.map((d) => smooth(tracks[d].us.slice(0, ready), SMOOTH));
    const highest = Math.max(100, ...lines.flat());
    const top = Math.ceil((highest * 1.08) / 50) * 50;
    const point = (value: number, i: number) => `${(((i + 0.5) / total) * width).toFixed(1)},${(WORK_HEIGHT * (1 - value / top)).toFixed(1)}`;
    return { top, paths: lines.map((line) => (line.length > 1 ? `M${line.map(point).join("L")}` : "")) };
  }, [tracks, ready, total, width]);
  const grid = Math.round(top / 2 / 50) * 50;
  return (
    <div className="work-plot" ref={ref} aria-hidden="true">
      <span className="work-tick" style={{ top: WORK_HEIGHT * (1 - grid / top) }}>{grid} µs</span>
      <svg width={width} height={WORK_HEIGHT}>
        <line className="grid" x1={0} x2={width} y1={WORK_HEIGHT * (1 - grid / top)} y2={WORK_HEIGHT * (1 - grid / top)} />
        <g className="uncover">
          {DETECTORS.map((d, i) => <path key={d} d={paths[i]} className={`line ${d}`} />)}
        </g>
      </svg>
    </div>
  );
}

type Props = {
  demo: DemoFile;
  tracks: Tracks;
  /** Blocks uncovered so far; may be fractional while playing. */
  shown: number;
  /** Also show computing time and the time-of-day slider. */
  full?: boolean;
  onSeek?: (block: number) => void;
};

export default function Stage({ demo, tracks, shown, full = false, onSeek }: Props) {
  const { warmup, block_size: block } = demo.config.evaluation;
  const total = (demo.config.stream.length - warmup) / block;
  const at = Math.floor(shown);
  const ready = blocksReady(tracks);
  const parts = useMemo(() => stretches(demo), [demo]);
  const [hover, setHover] = useState<{ block: number; x: number } | null>(null);
  const stage = useRef<HTMLDivElement>(null);
  const sofar = Object.fromEntries(DETECTORS.map((d) => [d, totals(tracks[d], 0, at)])) as Record<Detector, ReturnType<typeof totals>>;

  const point = (event: React.PointerEvent<HTMLElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const outer = stage.current?.getBoundingClientRect();
    const index = Math.floor(((event.clientX - box.left) / box.width) * total);
    setHover(outer && index >= 0 && index < at ? { block: index, x: event.clientX - outer.left } : null);
  };
  const watch = { onPointerMove: point, onPointerLeave: () => setHover(null) };
  const ticks = [0, 1, 2, 3, 4].map((i) => ({ left: i * 25, time: clockAt(demo.clock, Math.min(warmup + (i * total * block) / 4, demo.config.stream.length - 1)) }));

  return (
    <div className={`stage${full ? " full" : ""}`} ref={stage} style={{ "--shown": `${Math.min(100, (shown / total) * 100)}%` } as CSSProperties}>
      <div className="stage-phases" aria-hidden="true">
        {parts.map((phase) => (
          <span key={phase.key} className={`${phase.key}${shown > phase.first ? " reached" : ""}`} style={{ flexGrow: phase.end - phase.first }}>
            {phase.key === "known" ? "Known attack" : phase.key === "quiet" ? "Normal traffic" : `Drift: a new attack, ${phase.attack}`}
          </span>
        ))}
      </div>

      {DETECTORS.map((d) => {
        const t = sofar[d];
        const caught = percent(share(t.caught, t.attacks));
        return (
          <div className={`lane ${d}`} key={d}>
            <div className="lane-name">
              <strong>{APPROACHES[d].name}</strong>
              <span>{APPROACHES[d].said}</span>
            </div>
            <div className="lane-watch" {...watch}>
              <Lane track={tracks[d]} total={total} block={block} color={COLOR[d]}
                label={`${APPROACHES[d].name}: caught ${count(t.caught)} of ${count(t.attacks)} attack connections, missed ${count(t.missed)}, ${count(t.falseAlarms)} false alarms`} />
            </div>
            <div className="lane-score">
              <strong>{caught} <small>caught</small></strong>
              <span>{count(t.missed)} missed</span>
              <span>{count(t.falseAlarms)} false {t.falseAlarms === 1 ? "alarm" : "alarms"}</span>
            </div>
          </div>
        );
      })}

      {full && (
        <div className="lane work">
          <div className="lane-name">
            <strong>Computing time</strong>
            <span>Per connection</span>
          </div>
          <div className="lane-watch" {...watch}><Work tracks={tracks} total={total} /></div>
          <div className="lane-score work-score">
            {DETECTORS.map((d) => (
              <span key={d}><i className={`dash ${d}`} />{sofar[d].us == null ? "—" : `${Math.round(sofar[d].us!)} µs`}</span>
            ))}
            <small>average so far</small>
          </div>
        </div>
      )}

      <div className="stage-time">
        <div className="stage-ticks" aria-hidden="true">
          {ticks.map((tick) => <span key={tick.left} style={{ left: `${tick.left}%` }}>{tick.time}</span>)}
        </div>
        {full && onSeek && (
          <input
            type="range" min={0} max={total} step={1} value={at} aria-label="Move through the run"
            aria-valuetext={clockAt(demo.clock, warmup + at * block)} disabled={ready === 0}
            onChange={(event) => onSeek(Math.min(Number(event.target.value), ready))}
          />
        )}
      </div>

      {hover && (
        <div className="stage-tip" style={{ left: hover.x }} data-side={hover.x > (stage.current?.clientWidth ?? 0) * 0.6 ? "left" : "right"}>
          <strong>{clockAt(demo.clock, warmup + hover.block * block)}</strong>
          <span className="muted">
            {block} connections, {tracks.effort.tp[hover.block] + tracks.effort.fn[hover.block]} of them attacks
          </span>
          <table>
            <thead><tr><th /><th>Caught</th><th>Missed</th><th>False alarms</th><th>Time</th></tr></thead>
            <tbody>
              {DETECTORS.map((d) => (
                <tr key={d}>
                  <th scope="row"><i className={`dash ${d}`} />{APPROACHES[d].name}</th>
                  <td>{tracks[d].tp[hover.block]}</td>
                  <td>{tracks[d].fn[hover.block]}</td>
                  <td>{tracks[d].fp[hover.block]}</td>
                  <td>{Math.round(tracks[d].us[hover.block])} µs</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/** What the marks mean. The same four, wherever the lanes appear. */
export function StageKey() {
  return (
    <ul className="stage-key">
      <li><i className="up" />Up: attacks caught, blue for ours and grey for the others</li>
      <li><i className="missed" />Down, red: attacks missed</li>
      <li><i className="false" />Down, amber: false alarms, normal traffic flagged by mistake</li>
    </ul>
  );
}
