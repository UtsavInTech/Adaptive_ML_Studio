/** Live demo, the end of the story: our idea on this laptop, on real network traffic, now. A practice network runs inside the
 *  laptop; the person launches safe attacks on it and answers the detector's questions. On a computer that
 *  cannot read traffic, the same page plays a recorded session. */

import { useEffect, useState } from "react";

import NextLink from "../components/NextLink";
import { watchActions } from "../lib/api";
import { store, useLive } from "../lib/live";
import { HowItLearns, LiveResults, NoAnswers } from "../watch/Evidence";
import Lanes, { LanesKey } from "../watch/Lanes";
import data from "../watch/recorded.json";
import { stateAt, type Recorded } from "../watch/recorded";
import { answeredWrongly, count, describe, earlier, headline, percent, running, waiting, type FeedRow, type Offer, type Question, type WatchEvent, type WatchState } from "../watch/story";

const WHAT: Record<string, string> = {
  scan: "Knocks on 1,000 doors of the server to find an open one",
  guess: "Tries 300 passwords on the login page, one by one",
  flood: "Asks for the same page 1,500 times to keep the server busy",
  backup: "The office computer stores 60 files. Unusual, but fine",
};
const ORDER = ["scan", "guess", "flood", "backup"];
const recording = data as unknown as Recorded;
const SPEEDS = [1, 2, 4];
const day = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

export default function Watch() {
  useLive();
  /** Seconds into the recorded session, or null for the live page. */
  const [replay, setReplay] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const state: WatchState = replay === null ? store.watch : stateAt(recording, replay);
  const recorded = replay !== null;
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const online = store.connection === "live";
  const { phase } = state;
  const active = phase === "permission" || phase === "learning" || phase === "watching";
  const question = waiting(state);

  const act = async (call: () => Promise<unknown>) => {
    setBusy(true);
    setProblem(null);
    try {
      await call();
    } catch (error) {
      setProblem((error as Error).message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!playing) return;
    let last = performance.now();
    const timer = window.setInterval(() => {
      const seconds = Math.min(1, (performance.now() - last) / 1000); // a hidden tab does not jump ahead
      last = performance.now();
      setReplay((t) => (t === null ? t : Math.min(recording.seconds, t + seconds * speed)));
    }, 200);
    return () => window.clearInterval(timer);
  }, [playing, speed]);
  useEffect(() => { if (recorded && phase === "stopped") setPlaying(false); }, [recorded, phase]);
  const play = () => {
    setProblem(null);
    setReplay(recorded && phase !== "stopped" ? replay : 0);
    setPlaying(true);
  };

  // Y and N answer an open question, so a presenter need not aim with the mouse.
  useEffect(() => {
    if (!question || recorded || phase !== "watching") return;
    const press = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.altKey || event.metaKey || (event.target as HTMLElement).closest("input, textarea, select")) return;
      const key = event.key.toLowerCase();
      if (key === "y" || key === "n") void act(() => watchActions.answer(question.id, key === "y"));
    };
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  }, [question?.id, phase, recorded]);

  const now = headline(state);
  return (
    <div className="story demo watch">
      <header className="demo-head">
        <div className="demo-now" aria-live="polite">
          <h1>{now.title}</h1>
          <p>{now.text}</p>
        </div>
        <div className="demo-controls">
          {recorded ? (
            <>
              <button type="button" className="btn primary lg" onClick={() => (playing ? setPlaying(false) : play())}>{playing ? "Pause" : phase === "stopped" ? "Play again" : "Continue"}</button>
              <div className="speeds" role="group" aria-label="Speed">
                {SPEEDS.map((s) => <button type="button" key={s} aria-pressed={speed === s} onClick={() => setSpeed(s)}>{s}×</button>)}
              </div>
            </>
          ) : active
            ? <button type="button" className="btn lg" onClick={() => void act(watchActions.stop)} disabled={busy}>Stop</button>
            : <button type="button" className="btn primary lg" onClick={() => void act(() => watchActions.start())} disabled={busy || !online || !!state.cannot_run}>{phase === "idle" ? "Start watching" : "Start again"}</button>}
        </div>
      </header>

      {problem && <p className="note bad" role="alert"><strong>That did not work.</strong> {problem}</p>}
      {recorded ? (
        <p className="note">
          This is a recording of a real session on {day(recording.recorded.utc)}, without the traffic itself. In it, every question was answered after {recording.answer_after} seconds.{" "}
          {!active && <button type="button" className="link" onClick={() => { setPlaying(false); setReplay(null); }}>Back to live</button>}
        </p>
      ) : (state.cannot_run || !online) ? (
        <p className="note">{online ? state.cannot_run : "The server is not answering, so nothing can be watched live."} <button type="button" className="link" onClick={play}>Play a recorded session instead</button></p>
      ) : !active && (
        <p className="small watch-alternative">No time, or no permission? <button type="button" className="link" onClick={play}>Play a recorded session</button> instead.</p>
      )}

      {phase === "idle" || phase === "permission" || phase === "failed" ? <Before /> : (
        <>
          <div className="watch-main">
            <div>
              <div className="stage-box"><Lanes state={state} /></div>
              <LanesKey />
            </div>
            <Side state={state} question={question} busy={busy || recorded} recorded={recorded} act={act} />
          </div>
          <Attacks state={state} />
          <div className="split watch-below">
            <Learned state={state} busy={busy || recorded || phase !== "watching"} act={act} />
            {!recorded && <Feed rows={state.feed ?? []} site={state.site} />}
          </div>
        </>
      )}

      <HowItLearns />
      <LiveResults />
      <NoAnswers />

      <NextLink from="watch" />
    </div>
  );
}

function Before() {
  return (
    <section className="watch-before">
      <ol className="did">
        <li><strong>It learns what is normal.</strong> For about a minute it watches the visitors of a small website that runs only on this laptop.</li>
        <li><strong>You launch an attack.</strong> A port scan, password guessing or a flood of requests. They are real, but they can reach nothing outside this laptop.</li>
        <li><strong>It asks, you answer.</strong> When it sees something it does not know, it asks you once. From then on it catches that attack by itself.</li>
      </ol>
      <p className="reading">
        Beside it runs a detector that learned once: a deep network trained on this laptop’s graphics card with all 2.1 million
        connections of a 2017 recording. It gets the same traffic, and never learns again. Ours is a deep network of the same size that starts from nothing.
      </p>
      <p className="small">
        Windows asks for permission because the detector reads network traffic. The part with that right is one short file, and it keeps
        only addresses, sizes and times of this practice network.
      </p>
    </section>
  );
}

type Act = (call: () => Promise<unknown>) => Promise<void>;

/** The person's part: the open question, or something to launch. */
function Side({ state, question, busy, recorded, act }: { state: WatchState; question?: Question; busy: boolean; recorded: boolean; act: Act }) {
  if (state.phase === "learning") {
    const { done, of } = state.learning ?? { done: 0, of: 1 };
    return (
      <aside className="watch-side">
        <h2>Learning</h2>
        <label className="watch-progress">{done} of {of} connections<progress max={of} value={done} /></label>
        <p className="small">These count as normal, so nothing should be attacking now. That is why it starts at a quiet moment.</p>
      </aside>
    );
  }
  if (state.phase === "stopped") return <aside className="watch-side"><h2>Finished</h2>{state.packets !== undefined && <p>{count(state.packets)} packets read.</p>}</aside>;
  if (question) {
    return (
      <aside className="watch-side asks" role="alertdialog" aria-labelledby="watch-question">
        <h2 id="watch-question">Is this an attack?</h2>
        {describe(question.facts, state.usual, question.again).map((line) => <p key={line}>{line}</p>)}
        <div className="watch-answers">
          <button type="button" className="btn primary lg" disabled={busy} onClick={() => void act(() => watchActions.answer(question.id, true))}>Yes, an attack</button>
          <button type="button" className="btn lg" disabled={busy} onClick={() => void act(() => watchActions.answer(question.id, false))}>No, this is normal</button>
        </div>
        <p className="small">{recorded ? "In this recording, the answer comes by itself." : "Or press Y or N."}</p>
      </aside>
    );
  }
  const current = running(state);
  if (recorded) {
    return (
      <aside className="watch-side">
        <h2>{current ? `${current.name} is running` : "Quiet, only visitors"}</h2>
        <p>{current ? `${WHAT[current.kind]}.` : "Twelve visitors read pages, log in and download notes."}</p>
        <p className="small">Live, this is where you launch the attacks and answer the questions.</p>
      </aside>
    );
  }
  const last = state.events?.[state.events.length - 1];
  const wrong = last && state.questions?.find((q) => q.id === last.question && answeredWrongly(state, q));
  const offers = [...(state.events_offered ?? [])].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));
  const button = (o: Offer) => (
    <button type="button" key={o.kind} className="watch-offer" disabled={busy || !!current} onClick={() => void act(() => watchActions.act(o.kind))}>
      <strong>{o.name}</strong><span>{WHAT[o.kind]}</span>
    </button>
  );
  return (
    <aside className="watch-side">
      {wrong && (
        <div className="watch-change">
          <p>You answered “{wrong.attack ? "an attack" : "normal"}”.</p>
          <button type="button" className="btn primary" disabled={busy} onClick={() => void act(() => watchActions.answer(wrong.id, !wrong.attack))}>Change to “{wrong.attack ? "normal" : "an attack"}”</button>
        </div>
      )}
      <h2>{current ? `${current.name} is running` : "Launch a practice attack"}</h2>
      {offers.filter((o) => o.attack).map(button)}
      <h3>Or something harmless</h3>
      {offers.filter((o) => !o.attack).map(button)}
    </aside>
  );
}

/** One line per event, so the second time can be compared with the first. */
function Attacks({ state }: { state: WatchState }) {
  const events = state.events ?? [];
  if (!events.length) return null;
  const word = (e: WatchEvent) => (earlier(events, e) === 0 ? "first time" : earlier(events, e) === 1 ? "second time" : `time ${earlier(events, e) + 1}`);
  const result = (e: WatchEvent, who: "ours" | "once") => {
    const flagged = e[who].attack ?? 0;
    if (!e.seen) return <span className="muted">—</span>;
    const asked = e[who].asking ?? 0;
    if (e.attack) return <><b>{percent(flagged, e.seen)}</b> caught{asked > 0 && `, ${percent(asked, e.seen)} waited for your answer`}</>;
    return flagged ? <><b>{percent(flagged, e.seen)}</b> wrongly flagged</> : <>no false alarm</>;
  };
  return (
    <section>
      <h2>What happened, one by one</h2>
      <div className="scroll">
        <table className="plain watch-table">
          <thead><tr><th>Launched</th><th>From</th><th>Connections</th><th>Learn once</th><th>Ours</th><th>Did ours need you?</th></tr></thead>
          <tbody>
            {[...events].reverse().map((e) => (
              <tr key={e.id}>
                <th scope="row">{e.name}, {word(e)}{e.attack ? "" : " (harmless)"}</th>
                <td>{e.sender ?? "—"}</td>
                <td>{count(e.seen)}</td>
                <td>{result(e, "once")}</td>
                <td className="ours">{result(e, "ours")}</td>
                <td>{e.asked_after === null ? (e.to === null ? "Not so far" : "No") : `Asked ${state.questions?.find((q) => q.id === e.question)?.again ? "twice, first" : "once,"} after ${e.asked_after < 1 ? "less than a second" : `${Math.round(e.asked_after)} ${Math.round(e.asked_after) === 1 ? "second" : "seconds"}`}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Learned({ state, busy, act }: { state: WatchState; busy: boolean; act: Act }) {
  const answered = (state.questions ?? []).filter((q) => q.attack !== null);
  return (
    <div>
      <h2>What it learned from you</h2>
      {answered.length === 0 && <p>Nothing yet. Your answers appear here, and you can change them.</p>}
      <ul className="tidy">
        {answered.map((q) => (
          <li key={q.id} className="watch-learned">
            <p>
              <strong>{q.attack ? "An attack" : "Normal"}</strong>, you said. {describe(q.facts)[0]}
              {q.own[1] >= 20 && <> Tested without your answer, its own model agrees with you on {q.own[0]} of the last {q.own[1]}.</>}
              {answeredWrongly(state, q) && <strong className="watch-wrong"> This answer is not right.</strong>}
            </p>
            <button type="button" className="btn" disabled={busy} onClick={() => void act(() => watchActions.answer(q.id, !q.attack))}>Change to {q.attack ? "normal" : "an attack"}</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

const WORD = { normal: "normal", attack: "attack", asking: "asking you" } as const;

function Feed({ rows, site }: { rows: FeedRow[]; site?: string }) {
  return (
    <div>
      <h2>Connections, as they end</h2>
      {site && <p>Open <a href={site} target="_blank" rel="noreferrer">{site.replace("http://", "")}</a> in a new tab: your own visits appear on top here, as “you”, about 15 seconds after your last click.</p>}
      <div className="scroll">
        <table className="plain watch-feed">
          <thead><tr><th>From</th><th>Port</th><th>Sent</th><th>Received</th><th>Lasted</th><th>Ours says</th></tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={`${r.t}-${r.from}-${i}`} className={r.you ? "you" : undefined}>
                <td>{r.you ? <b>you</b> : r.from}</td><td>{r.port}</td><td>{count(r.sent)}</td><td>{count(r.received)}</td><td>{r.ms < 0.1 ? "under 0.1" : r.ms < 10 ? r.ms.toFixed(1) : count(Math.round(r.ms))} ms</td>
                <td className={r.ours ?? "learning"}>{r.ours ? WORD[r.ours] : "learning"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small">Addresses that start with 127 exist only inside this laptop. Those from 127.0.0.66 up are the attackers, a new one each time. The detector never uses an address to decide.</p>
    </div>
  );
}
