/** Results: how well it keeps up with drift and what that costs, the evidence, and what it does not show.
 *  Every number is read from a saved report (lib/reports.ts); the sentences around them are the team's
 *  reading. The live detector has its own results on its own page (watch/Evidence.tsx). */

import { useState } from "react";

import ComparisonTable from "../components/ComparisonTable";
import Meter from "../components/Meter";
import NextLink from "../components/NextLink";
import { APPROACHES, type Approach } from "../lib/names";
import { REPORTS, bigger, networkCost, networkDay, networkLearns, onceCaught, otherTime, rightAnswers, stepTimes, type OtherData, type Speed, type Step, type StepTimes } from "../lib/reports";
import { comparison, lessTime, limitWords, num, percent, whole, type Comparison, type Row } from "../lib/results";
import { href } from "../lib/router";

const DEVICES = [
  { tier: "small_sim", label: "Small device", like: "about a Raspberry Pi" },
  { tier: "micro_sim", label: "Very small device", like: "about an IoT gateway" },
];
const ORDER: Approach[] = ["static", "incremental", "joint", "effort"];
const DAYS = [{ day: "thursday", label: "Thursday" }, { day: "friday", label: "Friday" }];

/** The pipeline's steps in the four groups that matter, with one colour each. */
const STEPS: { step: Step; label: string }[] = [
  { step: "prepare", label: "Preparing the data" },
  { step: "guess", label: "Predicting" },
  { step: "learn", label: "Learning" },
  { step: "check", label: "Checking for drift, deciding effort" },
];

const report = (name: string) => href({ page: "testbed", report: name });
/** The two steps that cost most, as a share of the whole. */
const heavy = (t: StepTimes) => (t.prepare + t.learn) / t.total;

function TimeSpent() {
  const rows = (["incremental", "joint", "effort"] as Approach[]).map((method) => ({ method, time: stepTimes(method) })).filter((r): r is { method: Approach; time: StepTimes } => !!r.time);
  if (rows.length < 3) return null;
  const longest = Math.max(...rows.map((r) => r.time.total));
  const [everything, rules] = rows.map((r) => r.time);
  return (
    <section>
      <h2>Where the time goes</h2>
      <p className="intro">
        Our review paper left this question open: which step of the pipeline costs the most? We measured every step in the same run. When a model learns from
        everything, preparing the data and learning take {percent(heavy(everything), 0)} of the time. Checking for drift takes about {percent(rules.drift / rules.total, 0)}. So
        noticing a change is cheap, and those two steps are where ours saves.
      </p>
      <div className="steps" role="table" aria-label="Computing time per connection by step, in microseconds">
        {rows.map(({ method, time }) => (
          <div className="step-row" role="row" key={method}>
            <span className="step-name" role="rowheader">{APPROACHES[method].name}</span>
            <span className="step-track">
              {STEPS.map(({ step, label }) => {
                const us = time[step], width = (us / longest) * 100;
                return us >= 0.5 ? (
                  <span key={step} role="cell" className={`step ${step}`} style={{ width: `${width}%` }} title={`${label}: ${us.toFixed(0)} µs`} aria-label={`${label}: ${us.toFixed(0)} microseconds`}>
                    {width > 6 ? Math.round(us) : ""}
                  </span>
                ) : null;
              })}
            </span>
            <b role="cell">{Math.round(time.total)} µs</b>
          </div>
        ))}
      </div>
      <ul className="step-key">{STEPS.map(({ step, label }) => <li key={step}><i className={step} />{label}</li>)}</ul>
      <p className="source">Wednesday, 300,000 connections with many attacks, so the times are higher than in the table above. Small device. Source: <a href={report("effort")}>effort report</a>.</p>
    </section>
  );
}

/** What the review paper left open, one line each, and what came out. */
function PaperAnswers({ small, second }: { small: Comparison; second?: Comparison["sides"] }) {
  const everything = stepTimes("incremental"), rules = stepTimes("joint");
  if (!small.sides.joint || !second?.joint || !everything || !rules) return null;
  const { joint, effort } = small.sides;
  const rows = [
    { open: "Its five rules had not been tested", did: "We ran them on two days of traffic with new attacks", found: <>They keep up with drift, {percent(joint.caught)} of attacks caught, but run {limitWords(joint.us!, small.limitUs)}</> },
    { open: "Which step costs the most?", did: "We timed every step in the same run", found: <>Preparing and learning take {percent(heavy(everything), 0)}, checking for drift about {percent(rules.drift / rules.total, 0)}</> },
    { open: "How to react to drift and to limited resources together?", did: "We designed a controller that puts a price on computing time", found: <><b>As many attacks caught, with {lessTime(effort.us!, joint.us!)} time</b></> },
    { open: "Results of different studies cannot be compared", did: "The same data, computer and time limit for every approach", found: <>A second laptop agrees: {lessTime(second.effort.us!, second.joint.us!)} time there</> },
    { open: "Energy, and a real small device", did: "Not done", found: <>Still open</> },
  ];
  return (
    <section>
      <h2>What our review paper left open, and what we found</h2>
      <table className="late three answers">
        <thead><tr><th scope="col">Open in the paper</th><th scope="col">What we did</th><th scope="col">What we found</th></tr></thead>
        <tbody>
          {rows.map((r) => <tr key={r.open}><th scope="row">{r.open}</th><td data-label="What we did">{r.did}</td><td data-label="What we found">{r.found}</td></tr>)}
        </tbody>
      </table>
      <p className="source">
        The paper: Shikha, Kumar, Bansal and Kumari, “Adaptive Machine Learning Pipelines for Evolving Data Streams: A Comprehensive Review”, accepted at PAUL 2026.
        Sources: <a href={report("heldout")}>held-out</a>, <a href={report("effort")}>effort</a> and <a href={report("second_computer")}>second computer</a> reports.
      </p>
    </section>
  );
}

const OTHER: { data: OtherData; name: string; what: string }[] = [
  { data: "elec2", name: "Electricity", what: "Does the price rise or fall?" },
  { data: "occupancy", name: "Room occupancy", what: "Is somebody in the room?" },
];
const WHEN: { speed: Speed | "none"; name: string }[] = [{ speed: "fast", name: "After fast drift" }, { speed: "slow", name: "After slow drift" }, { speed: "none", name: "Without drift" }];

/** Fast and slow drift, on data that has nothing to do with networks: where ours keeps up, and where it does not pay. */
function OtherDrifts() {
  const rows = ORDER.map((approach) => ({ approach, cells: OTHER.flatMap(({ data }) => WHEN.map(({ speed }) => rightAnswers(data, approach, speed))) }));
  if (rows.some((r) => r.cells.some((c) => c == null))) return null;
  const us = (data: OtherData, approach: Approach) => Math.round(otherTime(data, approach) ?? 0);
  const calm = (approach: Approach) => percent(rightAnswers("occupancy", approach, "none"), 0);
  return (
    <section>
      <h2>Fast and slow drift, on other data</h2>
      <p className="intro">
        Attacks start suddenly. Drift can also come slowly. So we ran the same approaches, unchanged, on two small datasets that have nothing to do with
        networks. We added a drift that comes at once, and drifts that take 2,000 rows. The table shows how often each was right afterwards.
      </p>
      <div className="scroll">
        <table className="late bigger points">
          <thead>
            <tr><th scope="col" rowSpan={2}>Right answers</th>{OTHER.map((o) => <th scope="colgroup" colSpan={3} key={o.data}>{o.name}<small>{o.what}</small></th>)}</tr>
            <tr>{OTHER.flatMap((o) => WHEN.map((w) => <th scope="col" key={o.data + w.speed}>{w.name}</th>))}</tr>
          </thead>
          <tbody>
            {rows.map(({ approach, cells }) => (
              <tr key={approach} className={approach === "effort" ? "effort" : undefined}>
                <th scope="row">{APPROACHES[approach].name}</th>
                {cells.map((c, i) => <td className={`number${i % 3 === 2 ? " same-rows" : ""}`} key={i}>{percent(c, 0)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="reading">
        <strong>Ours keeps up with slow drift as with fast drift.</strong> Afterwards it is about as often right as without one. So are the rules from our
        paper. Learning from everything recovers only in part.
      </p>
      <p className="reading">
        <strong>But it saves no time here.</strong> Ours needs {us("elec2", "effort")} µs per row on electricity and {us("occupancy", "effort")} on room occupancy, learning from
        everything {us("elec2", "incremental")} and {us("occupancy", "incremental")}. A row has only 8 or 5 measurements, a network connection has 83. So there is little work to skip,
        and deciding costs time, too.
      </p>
      <p className="reading">
        <strong>And a weak spot showed.</strong> Without any drift, in the calm room data, ours was right {calm("effort")} of the time and learning from everything {calm("incremental")}. More
        than half of that gap is one false alarm, which put a fresh model in place that knew too little.
      </p>
      <p className="source">
        Mean of five drifts in different places of each dataset, over the 2,000 rows after each was complete. “Without drift” is the same rows, left as they were.
        Source: <a href={report("slow_drift")}>slow drift report</a>.
      </p>
    </section>
  );
}

const BIGGER = [
  { key: "forest", name: "Random forest", said: "Learned once, from all earlier days", who: "static" },
  { key: "network", name: "Deep network", said: "Learned once, from all earlier days", who: "static" },
  { key: "tree", name: "Ours, a small tree", said: "Keeps learning, when it matters", who: "effort" },
  { key: "always", name: "Deep network", said: "Keeps learning, from everything", who: "all" },
  { key: "our rule", name: "Ours, a deep network", said: "Keeps learning, when it matters. In the live demo", who: "effort" },
] as const;
type Key = (typeof BIGGER)[number]["key"];

function DeepNetwork() {
  const own = DAYS.map(({ day }) => REPORTS.heldout.find((r) => r.setting === day && r.method === "effort" && r.tier === "small_sim"));
  const ownTime = comparison(REPORTS.second, [], "small_sim")?.sides.effort.us ?? null;
  const rows = BIGGER.map((b) => {
    if (b.key === "tree") return { ...b, days: own.map((r) => ({ caught: num(r?.recall) ?? 0, mistakes: num(r?.errors) ?? 0 })), us: ownTime };
    if (b.key === "always" || b.key === "our rule") return { ...b, days: DAYS.map(({ day }) => networkDay(b.key, day)), us: networkCost(b.key) };
    return { ...b, days: DAYS.map(({ day }) => bigger(b.key, day)), us: null };
  });
  if (rows.some((r) => r.days.some((d) => !d))) return null;
  const mistakes = (key: Key) => { const d = rows.find((r) => r.key === key)!.days; return (d[0]!.mistakes + d[1]!.mistakes) / 2; };
  const time = (key: Key) => rows.find((r) => r.key === key)!.us ?? 0;
  const thursday = (key: Key) => rows.find((r) => r.key === key)!.days[0]!.caught;
  return (
    <section>
      <h2>Does the idea work in a deep network too?</h2>
      <p className="intro">
        Yes. Our controller decides when to learn, not what does the learning. So we tried larger models on the same two days, too. The first two
        in this table were trained on this laptop’s graphics card. The deep networks that keep learning work without one.
      </p>
      <div className="scroll">
        <table className="late bigger">
          <thead><tr><th scope="col">Model</th>{DAYS.map((d) => <th scope="col" key={d.day}>{d.label}, attacks caught</th>)}<th scope="col">Mistakes a day</th><th scope="col">Time per connection</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.key} className={r.who === "effort" ? "effort" : undefined}>
                <th scope="row">{r.name}<small>{r.said}</small></th>
                {r.days.map((d, i) => <td key={DAYS[i].day}><Meter share={d!.caught} who={r.who} /></td>)}
                <td className="number">{whole((r.days[0]!.mistakes + r.days[1]!.mistakes) / 2)}</td>
                <td className="number">{r.us == null ? "—" : `${Math.round(r.us)} µs`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="reading">
        <strong>A bigger model does not solve drift.</strong> The deep network that learned once caught {percent(thursday("network"), 0)} on Thursday and nearly everything on Friday, when
        the attacks resembled earlier ones. One of the same size catches {percent(thursday("always"), 0)} on Thursday if it keeps learning.
      </p>
      <p className="reading">
        <strong>Our idea makes it cheaper.</strong> The deep network then learns from {percent(networkLearns("our rule", DAYS.map((d) => d.day)), 0)} of the traffic,
        needs {Math.round(time("our rule"))} µs instead of {Math.round(time("always"))}, and makes about as few mistakes: {whole(mistakes("our rule"))} a day instead of {whole(mistakes("always"))}.
      </p>
      <p className="source">
        Times: one core of this laptop’s processor, without the graphics card, learning included. The deep networks run in a compiled library and the tree in plain Python, so
        the times say little about which is quicker on a small device. The deep networks learn after every 32 connections, the tree after each one. All three that keep
        learning start each day from 1,000 connections. Source: <a href={report("deep")}>report on bigger models</a>.
      </p>
    </section>
  );
}

function Evidence() {
  const cell = (day: string, method: string, tier: string) => REPORTS.heldout.find((r) => r.setting === day && r.method === method && r.tier === tier);
  const range = (r: Row) => `${(num(r.kappa_temporal) ?? 0).toFixed(2)} [${(num(r.kappa_temporal_low) ?? 0).toFixed(2)}, ${(num(r.kappa_temporal_high) ?? 0).toFixed(2)}]`;
  return (
    <details className="more">
      <summary>Each day and device separately</summary>
      <div className="scroll">
        <table className="plain">
          <thead><tr><th>Day</th><th>Device</th><th>Approach</th><th>Mistakes</th><th>Gain over copying the last answer [95% interval]</th><th>Time per connection</th></tr></thead>
          <tbody>
            {DAYS.flatMap(({ day, label }) => DEVICES.flatMap(({ tier, label: device }) => (["incremental", "joint", "effort"] as Approach[]).map((method) => {
              const r = cell(day, method, tier);
              const limit = num(cell(day, "effort", tier)?.budget_us);
              if (!r) return null;
              return (
                <tr key={day + tier + method} className={method}>
                  <td>{label}</td><td>{device}</td><th scope="row">{APPROACHES[method].name}</th>
                  <td>{whole(num(r.errors))}</td><td>{range(r)}</td>
                  <td>{whole(num(r.mean_us))} µs{limit ? `, ${limitWords(num(r.mean_us) ?? 0, limit)}` : ""}</td>
                </tr>
              );
            })))}
          </tbody>
        </table>
      </div>
      <p className="small">
        Gain over copying (its technical name is κ-temporal): 0 is no better than repeating the last answer, 1 is perfect. For the
        rules, numbers are the mean of three runs, which differ because their decisions depend on measured time. Ours gave the same
        predictions all three times. On Friday’s very small device, ours ran {limitWords(num(cell("friday", "effort", "micro_sim")?.mean_us) ?? 0, 50)}.
      </p>
    </details>
  );
}

export default function Results() {
  const [tier, setTier] = useState("small_sim");
  const data = comparison(REPORTS.heldout, REPORTS.once, tier);
  const small = comparison(REPORTS.heldout, REPORTS.once, "small_sim");
  const second = comparison(REPORTS.second, [], "small_sim")?.sides;
  const copyWeek = REPORTS.week.find((r) => r.method === "no_change");
  const copyDays = DAYS.map(({ day }) => num(REPORTS.heldout.find((r) => r.setting === day && r.method === "no_change" && r.tier === "small_sim")?.errors) ?? 0);
  const copyMistakes = copyDays.reduce((a, b) => a + b, 0) / copyDays.length;
  if (!data || !small?.sides.joint) return <div className="story"><h1>The saved results are missing</h1><p>They are read from research_testbed/reports.</p></div>;
  const { effort, joint, incremental, static: frozen } = data.sides;
  const saved = lessTime(small.sides.effort.us!, small.sides.joint.us!);

  return (
    <div className="story results">
      <header className="opening plain-opening">
        <h1>It keeps up with drift, with {saved} computing time</h1>
        <p className="lead">
          Tested on Thursday and Friday of a recorded week: 909,633 connections, on two days we did not use while building it. Both days bring attacks that
          the days before did not have. That is the drift. The {saved} is against the five rules from our own review paper.
        </p>
      </header>

      <section>
        <div className="section-top">
          <h2>Four approaches, the same drift</h2>
          <div className="switch" role="group" aria-label="Device size">
            {DEVICES.map((d) => <button type="button" key={d.tier} aria-pressed={tier === d.tier} onClick={() => setTier(d.tier)}>{d.label}<small>{d.like}</small></button>)}
          </div>
        </div>
        <ComparisonTable data={data} order={ORDER} detail />
        <p className="reading">
          {frozen && (
            <>
              <strong>Why keep learning?</strong> The model that learned once had every earlier day to learn from. It still caught only {percent(onceCaught("thursday"))} of Thursday’s
              attacks, because it had seen nothing like them.
            </>
          )}
        </p>
        <p className="reading">
          <strong>Why not always?</strong> Learning from everything ran {limitWords(incremental.us!, data.limitUs)}, the paper’s rules {limitWords(joint!.us!, data.limitUs)}, and ours {limitWords(effort.us!, data.limitUs)}.
        </p>
        <p className="source">
          Averages of the two days. Computing times come from one laptop (Apple M1, 12 November 2026), with the device’s limit imitated
          in software. Another computer gives other times; what counts is each approach against the others. Source: <a href={report("heldout")}>held-out report</a>
          {frozen && <> and <a href={report("learn_once")}>learn-once report</a></>}.
        </p>
      </section>

      <TimeSpent />
      <PaperAnswers small={small} second={second} />

      <section className="split">
        <div>
          <h2>Why you can trust it</h2>
          <ul className="tidy">
            <li><strong>New days.</strong> We designed the controller on Tuesday’s and Wednesday’s traffic, then ran it unchanged on Thursday and Friday.</li>
            <li><strong>No peeking.</strong> Each connection is guessed first. Only then is the right answer shown.</li>
            <li><strong>Repeatable.</strong> Ours was run three times and made exactly the same decisions each time.</li>
            {second?.joint && (
              <li><strong>Not one computer’s luck.</strong> We repeated it on a different laptop. Ours needed {lessTime(second.effort.us!, second.joint.us!)} time than the paper’s rules there, and made {whole(second.effort.mistakes)} mistakes a day, as before. <a href={report("second_computer")}>Source</a></li>
            )}
          </ul>
          <Evidence />
        </div>
        <div>
          <h2>Why we do not quote accuracy</h2>
          <p>
            Attacks come in long bursts. A model that just repeats the last right answer, without looking at the connection, is
            right {percent(num(copyWeek?.accuracy))} of the time. So a high accuracy proves nothing here.
          </p>
          <p>
            We count mistakes instead. Repeating the last answer makes {whole(copyMistakes)} mistakes a day. Ours makes {whole(small.sides.effort.mistakes)}.
          </p>
        </div>
      </section>

      <OtherDrifts />
      <DeepNetwork />

      <section>
        <h2>What these results do not show</h2>
        <ul className="limits-list">
          <li><strong>No real device.</strong> The time limit is our assumption, imposed in software on a laptop. Energy use was not measured.</li>
          <li><strong>One recorded network.</strong> The time we save was measured on one week from a research lab in 2017, with real attack tools and programs that imitate office users. On data with few measurements ours saves none.</li>
          <li><strong>The right answer comes at once.</strong> In these tests the model is told after each guess whether it was right. The <a href={href({ page: "watch" })}>live demo</a> shows what happens when nobody does.</li>
          <li><strong>Not a new learning algorithm.</strong> Decision trees, neural networks and the drift alarm are standard methods. What is ours decides when and how much they learn.</li>
          <li><strong>Not the most accurate model there is.</strong> The deep network makes fewer mistakes than our small tree. So does a forest of trees that keeps learning, at six times the computing time or more.</li>
          <li><strong>Slow and rare attacks are mostly missed</strong>, by every approach here.</li>
        </ul>
      </section>

      <NextLink from="results" />
    </div>
  );
}
