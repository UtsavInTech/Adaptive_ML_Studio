/** Replay: a new attack arrives in the recorded week, and three detectors meet it.
 *
 *  The live run processes real connections on this computer, as fast as it can; the page shows it at a
 *  steady pace so it can be followed and paused. The recording is an earlier run of exactly the same
 *  thing, for when the server or the dataset is not there. Both are drawn by the same code. */

import { useCallback, useEffect, useMemo, useState } from "react";

import recording from "../demo/friday.json";
import Stage, { StageKey } from "../demo/Stage";
import {
  DETECTORS, blocksReady, clockAt, emptyTracks, learningStory, percent, share, story, stretches, totals, tracksFromBlocks, verdict,
  type DemoFile, type Story,
} from "../demo/replay";
import { api } from "../lib/api";
import { liveActions, store, useLive } from "../lib/live";
import { APPROACHES } from "../lib/names";
import { href } from "../lib/router";

const demo = recording as unknown as DemoFile;
const { warmup: WARMUP, block_size: BLOCK } = demo.config.evaluation;
const TOTAL = (demo.config.stream.length - WARMUP) / BLOCK;
const BLOCKS_PER_SECOND = 12;
const SPEEDS = [1, 2, 4];
const EMPTY = emptyTracks();
const STRETCHES = stretches(demo);

type Source = "live" | "recording";

const day = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
const count = (value: number) => value.toLocaleString("en-US");

/** The store holds whichever live run came last; only one started from this page counts here. */
const isDemoRun = () => store.name === demo.name && !!store.config;

export default function Demo() {
  useLive();
  const mine = isDemoRun();
  const [source, setSource] = useState<Source | null>(mine ? "live" : null);
  const [shown, setShown] = useState(mine && store.final ? TOTAL : 0);
  const [playing, setPlaying] = useState(mine && store.active);
  const [speed, setSpeed] = useState(1);
  const [starting, setStarting] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [hasData, setHasData] = useState<boolean | null>(null);

  const online = store.connection === "live";
  useEffect(() => {
    if (online) api.datasets().then((all) => setHasData(!!all.find((d) => d.id === "cicids2017")?.available)).catch(() => setHasData(null));
  }, [online]);

  // After a page reload the last run arrives from the server a moment later.
  useEffect(() => {
    if (source === null && mine && (store.active || store.final)) {
      setSource("live");
      setShown(store.active ? 0 : TOTAL);
      setPlaying(store.active);
    }
  }, [source, mine, store.active, !!store.final]);

  const received = store.status.sample;
  // The store adds blocks to the same lists, and the last ones come after the run reports its last
  // row, so what has to be watched is how many blocks there are.
  const arrived = DETECTORS.map((d) => store.blocks[d]?.length ?? 0).join();
  const tracks = useMemo(
    () => (source === "recording" ? demo.tracks : source === "live" && mine ? tracksFromBlocks(store.blocks, WARMUP) : EMPTY),
    [source, mine, store.blocks, arrived],
  );
  const ready = blocksReady(tracks);
  const finished = source !== null && shown >= TOTAL;
  const failed = source === "live" && mine && !!store.error;
  const cutShort = source === "live" && mine && !store.active && !!store.final && ready < TOTAL && shown >= ready;
  const learning = source === "live" && ready === 0 && !finished && !problem && !failed && !cutShort;

  useEffect(() => {
    if (!playing || ready === 0) return;
    let frame = 0;
    let last = performance.now();
    const step = (now: number) => {
      const seconds = Math.min(0.25, (now - last) / 1000); // a hidden tab does not jump ahead
      last = now;
      setShown((value) => Math.min(ready, value + seconds * BLOCKS_PER_SECOND * speed));
      frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [playing, ready, speed]);
  useEffect(() => { if (finished) setPlaying(false); }, [finished]);

  const play = (next: Source) => {
    setProblem(null);
    setSource(next);
    setShown(0);
    setPlaying(true);
  };
  const startLive = useCallback(async () => {
    setStarting(true);
    setProblem(null);
    try {
      await liveActions.start({ config: demo.config, name: demo.name });
      play("live");
    } catch (error) {
      setSource(null);
      setProblem((error as Error).message);
    } finally {
      setStarting(false);
    }
  }, []);
  const stopOther = async () => {
    try {
      await liveActions.command("stop");
      setProblem(null);
    } catch (error) {
      setProblem((error as Error).message);
    }
  };

  const canRunLive = online && hasData !== false;
  const otherRun = store.active && !mine;
  const testing = store.job?.status === "running";
  const row = WARMUP + Math.floor(shown) * BLOCK;
  const time = clockAt(demo.clock, source === null ? WARMUP : learning ? Math.min(received, WARMUP) : Math.min(row, demo.config.stream.length - 1));

  const now: Story = source === null
    ? { title: "Three detectors, the same traffic", text: "This is Friday afternoon on a research network, recorded in 2017. Before the hour is out, an attack that none of the three has seen will begin." }
    : failed || cutShort
      ? { title: "The run stopped early", text: ready > 0 ? "What was measured up to that point is shown. Start it again, or play the recording." : "Nothing was measured. Start it again, or play the recording." }
      : finished ? verdict(demo, tracks) : learning ? learningStory(WARMUP) : story(demo, tracks, Math.max(1, Math.floor(shown)));

  return (
    <div className="story demo">
      <header className="demo-head">
        <div className="demo-now" aria-live="polite">
          <h1>{now.title}</h1>
          <p>{now.text}</p>
        </div>
        <div className="demo-side">
          <p className="demo-clock"><strong>{time}</strong><span>{demo.date}</span></p>
          <div className="demo-controls">
            {source === null || finished || failed || cutShort ? (
              canRunLive
                ? <button type="button" className="btn primary lg" onClick={() => void startLive()} disabled={starting || otherRun || testing}>{starting ? "Starting…" : source === null ? "Start" : "Run again"}</button>
                : <button type="button" className="btn primary lg" onClick={() => play("recording")}>{source === null ? "Play the recording" : "Play again"}</button>
            ) : (
              <button type="button" className="btn primary lg" onClick={() => setPlaying(!playing)} disabled={learning}>{learning ? "Learning…" : playing ? "Pause" : "Continue"}</button>
            )}
            <div className="speeds" role="group" aria-label="Speed">
              {SPEEDS.map((s) => <button type="button" key={s} aria-pressed={speed === s} onClick={() => setSpeed(s)}>{s}×</button>)}
            </div>
          </div>
        </div>
      </header>

      {problem && <p className="note bad" role="alert"><strong>The replay could not start.</strong> {problem}</p>}
      {otherRun && source !== "recording" && (
        <p className="note">Another test, “{store.name}”, is using the computer. <button type="button" className="link" onClick={() => void stopOther()}>Stop it</button></p>
      )}
      {testing && source === null && (
        <p className="note">A test started under Advanced is still running. <a href={href({ page: "testbed" })}>See it</a>, or play the recording below.</p>
      )}

      <div className="stage-box">
        <Stage demo={demo} tracks={tracks} shown={shown} full onSeek={(block) => { setPlaying(false); setShown(block); }} />
        {learning && (
          <div className="stage-learning" role="status">
            <label>
              {store.status.lifecycle === "warming_up" || received > 0 ? `Learning: ${count(Math.min(received, WARMUP))} of ${count(WARMUP)} connections` : "Opening the recorded traffic"}
              <progress max={WARMUP} value={Math.min(received, WARMUP)} />
            </label>
          </div>
        )}
      </div>
      <StageKey />

      <p className="demo-source">
        {source === "live"
          ? finished ? "This run was made live on this computer." : "Running now on this computer. The detectors work faster than the screen shows, so that you can follow."
          : source === "recording"
            ? `A recording of a real run, made on ${day(demo.recorded.utc)} (${demo.recorded.computer}).`
            : canRunLive ? "It runs live on this computer and takes about a minute." : online ? "The network dataset is not on this computer, so this page plays a recording of a real run." : "The server is not answering, so this page plays a recording of a real run."}
        {canRunLive && (source === null || finished || failed || cutShort) && <> <button type="button" className="link" onClick={() => play("recording")}>{source === "recording" ? "Play it again" : "Play the recording instead"}</button></>}
        {finished && source === "live" && store.final && <> <a href={href({ page: "experiment", id: store.final.experiment_id })}>Open the saved run</a></>}
      </p>

      <section className="split">
        <div>
          <h2>What you are looking at</h2>
          <p>
            Every moment, connections arrive: someone opens a web page, sends a file, or attacks a server. Each detector says
            “normal” or “attack” for each one, before it is told the right answer.
          </p>
          <p>
            All three first learn from the same 12,000 connections, with a port scan going on among them. Then the first one stops
            learning, like a detector that is trained once and installed. The other two carry on.
          </p>
        </div>
        <div>
          <h2>What to watch for</h2>
          <p>
            <strong>At 15:56</strong> the red starts. A flood of a kind none of them has seen begins, and the detector that stopped
            learning misses much of it.
          </p>
          <p>
            <strong>In between</strong>, look at the blue line at the bottom. It drops while the traffic is normal and rises when
            the attack begins. That is our idea: work hard only when something changes.
          </p>
        </div>
      </section>

      {ready > 0 && shown >= 1 && (
        <details className="more">
          <summary>The same numbers as a table</summary>
          <div className="scroll">
            <table className="plain">
              <thead><tr><th>Stretch of traffic</th><th>Detector</th><th>Attacks</th><th>Caught</th><th>Missed</th><th>False alarms</th><th>Time per connection</th></tr></thead>
              <tbody>
                {STRETCHES.flatMap((phase) => DETECTORS.map((d) => {
                  const to = Math.min(Math.floor(shown), phase.end);
                  const t = totals(tracks[d], phase.first, to);
                  if (to <= phase.first) return null;
                  return (
                    <tr key={phase.key + d}>
                      <td>{phase.key === "known" ? "Known attack" : phase.key === "quiet" ? "Normal traffic" : "New attack"}</td>
                      <th scope="row">{APPROACHES[d].name}</th>
                      <td>{count(t.attacks)}</td><td>{percent(share(t.caught, t.attacks))}</td><td>{count(t.missed)}</td><td>{count(t.falseAlarms)}</td>
                      <td>{t.us == null ? "—" : `${Math.round(t.us)} µs`}</td>
                    </tr>
                  );
                }))}
              </tbody>
            </table>
          </div>
        </details>
      )}

      <nav className="next-link" aria-label="Next page"><a href={href({ page: "results" })}>Back to the results <span aria-hidden="true">→</span></a></nav>
    </div>
  );
}
