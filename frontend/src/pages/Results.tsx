/** Results: the claim, the evidence, and what it does not show. Every number is read from a saved
 *  report (lib/reports.ts); the sentences around them are the team's reading. */

import { useState } from "react";

import ComparisonTable from "../components/ComparisonTable";
import NextLink from "../components/NextLink";
import { APPROACHES, type Approach } from "../lib/names";
import { REPORTS, bigger, liveShare, liveVisits, networkCost, networkDay, networkLearns, onceCaught } from "../lib/reports";
import { comparison, lessTime, limitWords, num, percent, whole, type Row } from "../lib/results";
import { href } from "../lib/router";

const DEVICES = [
  { tier: "small_sim", label: "Small device", like: "about a Raspberry Pi" },
  { tier: "micro_sim", label: "Very small device", like: "about an IoT gateway" },
];
const ORDER: Approach[] = ["static", "incremental", "joint", "effort"];
const DAYS = [{ day: "thursday", label: "Thursday" }, { day: "friday", label: "Friday" }];

/** The pipeline's steps in the four groups that matter, with one colour each. */
const STEPS = [
  { label: "Preparing the data", keys: ["C_pre", "C_fs"], tone: "prepare" },
  { label: "Guessing", keys: ["C_inf"], tone: "guess" },
  { label: "Learning", keys: ["C_upd", "C_ret"], tone: "learn" },
  { label: "Checking for change, deciding effort", keys: ["C_drift", "C_ctrl"], tone: "check" },
];

const report = (name: string) => href({ page: "testbed", report: name });
const sum = (row: Row, keys: string[]) => keys.reduce((total, key) => total + (num(row[key]) ?? 0), 0);

function TimeSpent() {
  const rows = (["incremental", "joint", "effort"] as Approach[])
    .map((method) => ({ method, row: REPORTS.effort.find((r) => r.setting === "core" && r.method === method && r.tier === "small_sim") }))
    .filter((r): r is { method: Approach; row: Row } => !!r.row);
  const total = (row: Row) => STEPS.reduce((all, step) => all + sum(row, step.keys), 0);
  const longest = Math.max(...rows.map(({ row }) => total(row)));
  const full = rows[0]?.row;
  const big = full ? (sum(full, STEPS[0].keys) + sum(full, STEPS[2].keys)) / total(full) : null;
  return (
    <section>
      <h2>Where the time goes</h2>
      <p className="intro">
        Our review paper left this open. We measured it: when a detector learns from everything, preparing the data and learning
        take {percent(big, 0)} of its time. Checking whether the traffic has changed costs almost nothing. So those two steps are
        where ours saves.
      </p>
      <div className="steps" role="table" aria-label="Computing time per connection by step, in microseconds">
        {rows.map(({ method, row }) => (
          <div className="step-row" role="row" key={method}>
            <span className="step-name" role="rowheader">{APPROACHES[method].name}</span>
            <span className="step-track">
              {STEPS.map((step) => {
                const us = sum(row, step.keys);
                const width = (us / longest) * 100;
                return us >= 0.5 ? (
                  <span key={step.label} role="cell" className={`step ${step.tone}`} style={{ width: `${width}%` }} title={`${step.label}: ${us.toFixed(0)} µs`} aria-label={`${step.label}: ${us.toFixed(0)} microseconds`}>
                    {width > 6 ? Math.round(us) : ""}
                  </span>
                ) : null;
              })}
            </span>
            <b role="cell">{Math.round(total(row))} µs</b>
          </div>
        ))}
      </div>
      <ul className="step-key">{STEPS.map((step) => <li key={step.label}><i className={step.tone} />{step.label}</li>)}</ul>
      <p className="source">Wednesday, 300,000 connections with many attacks, so the times are higher than in the table above. Small device. Source: <a href={report("effort")}>effort report</a>.</p>
    </section>
  );
}

const Meter = ({ share, who = "all", digits = 0 }: { share: number | null; who?: "static" | "effort" | "all"; digits?: number }) => (
  <div className={`meter-cell ${who}`}><span className="bar"><i className="fill" style={{ width: `${(share ?? 0) * 100}%` }} /></span><b>{percent(share, digits)}</b></div>
);

const ATTACKS = ["Port scan", "Password guessing", "Request flood"];

function LiveResults() {
  const ours = liveVisits("ours"), once = liveVisits("learn once");
  const rounds = REPORTS.live[0]?.rounds;
  if (!ours || !once) return null;
  return (
    <section>
      <h2>Live, on our laptop</h2>
      <p className="intro">
        Real traffic of the practice network, {rounds} rounds, with the attacks in a different order each time. Both detectors are deep
        networks of the same size. One studied the whole recorded week, 2.1 million connections, and stopped. Ours starts every round knowing
        nothing, and keeps learning.
      </p>
      <table className="late three">
        <thead><tr><th scope="col">Attack connections caught</th><th scope="col">Learn once</th><th scope="col">Ours, first time</th><th scope="col">Ours, second time</th></tr></thead>
        <tbody>
          {ATTACKS.map((attack) => (
            <tr key={attack}>
              <th scope="row">{attack}</th>
              <td data-label="Learn once"><Meter share={liveShare("learn once", attack, 1)} who="static" /></td>
              <td data-label="Ours, first time"><Meter share={liveShare("ours", attack, 1)} who="effort" /></td>
              <td data-label="Ours, second time"><Meter share={liveShare("ours", attack, 2)} who="effort" /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="reading">
        <strong>The first time</strong> includes the seconds until a person had answered. <strong>The second time</strong> came from another
        computer, and it asked nothing. Of {whole(ours.visits)} ordinary visits, ours called {ours.wrong || "none"} an attack, the one that learned once {once.wrong}.
      </p>
      <p className="source">The person was simulated here: right answers, 6 seconds after each question, three questions a round. Source: <a href={report("live")}>live report</a>.</p>
    </section>
  );
}

function NoAnswers() {
  const at = (day: string, mode: string) => num(REPORTS.checks.find((r) => r.day === day && r.mode === mode)?.recall);
  const lab = (day: string) => REPORTS.lab.find((r) => r.day === day);
  const now = (day: string) => REPORTS.labNow.find((r) => r.day === day);
  const rows = [
    { name: "It learns the right answer at once", said: "As in the table above", cells: DAYS.map(({ day }) => num(REPORTS.heldout.find((r) => r.setting === day && r.method === "effort" && r.tier === "small_sim")?.recall)), who: "effort" as const },
    { name: "An hour late", said: "Learning from everything", cells: DAYS.map(({ day }) => at(day, "late")), who: "all" as const },
    { name: "Never. It asks a person", said: "The live detector, first version", cells: DAYS.map(({ day }) => num(lab(day)?.caught_share)), who: "effort" as const },
  ];
  if (rows.some((r) => r.cells.some((c) => c == null))) return null;
  const false_ = DAYS.map(({ day }) => num(lab(day)!.false_share) ?? 0);
  return (
    <section>
      <h2>In real life, nobody gives it the right answer</h2>
      <p className="intro">
        On the recorded days a detector is told after each guess whether it was right. A real network does not do that. So we ran the live
        detector on the same two days without telling it anything. It could only ask a person.
      </p>
      <table className="late">
        <thead><tr><th scope="col">Attacks caught, when the right answer comes…</th>{DAYS.map((d) => <th scope="col" key={d.day}>{d.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((r, k) => (
            <tr key={r.name}>
              <th scope="row">{r.name}<small>{r.said}</small></th>
              {r.cells.map((c, i) => (
                <td key={DAYS[i].day}>
                  <Meter share={c} who={r.who} digits={c! < 0.2 && c! > 0 ? 1 : 0} />
                  {k === 2 && <small>{lab(DAYS[i].day)!.questions} questions, about {Math.round(num(lab(DAYS[i].day)!.questions_an_hour) ?? 0)} an hour. {percent(num(lab(DAYS[i].day)!.asking_share), 0)} more were waiting for an answer</small>}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        <strong>One answer spoiled Thursday.</strong> The person was asked about fifteen odd connections of one computer and said “normal”, as the
        dataset does. Then a port scan came that looked the same, and it was let through. Since then ours asks again when something it was told is normal
        comes 20 times as often. The detector on the Live page has that rule and catches {percent(num(now("thursday")?.caught_share), 0)} on Thursday and {percent(num(now("friday")?.caught_share), 0)} on
        Friday. Thursday gave us the idea, so that is no fair test of it any more.
      </p>
      <p>
        <strong>What it costs:</strong> a person at the screen, and false alarms on {percent(false_[0], 2)} and {percent(false_[1], 2)} of normal connections. The person was simulated.
      </p>
      <p className="source">Source: <a href={report("live")}>live report</a> and <a href={report("checks")}>late answers report</a>.</p>
    </section>
  );
}

const BIGGER = [
  { key: "forest", name: "Random forest", said: "Learned once, from all earlier days", who: "static" },
  { key: "network", name: "Deep network", said: "Learned once, from all earlier days", who: "static" },
  { key: "tree", name: "Ours, a small tree", said: "Keeps learning, when it matters", who: "effort" },
  { key: "always", name: "Deep network", said: "Keeps learning, from everything", who: "all" },
  { key: "our rule", name: "Ours, a deep network", said: "Keeps learning, when it matters. On the Live page", who: "effort" },
] as const;
type Key = (typeof BIGGER)[number]["key"];

function BiggerModels() {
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
      <h2>Would a bigger model do better?</h2>
      <p className="intro">
        We tried larger models on the same two days. The first two were trained on this laptop’s graphics card. The deep networks that keep
        learning work without one.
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
        <strong>Learning once is a gamble.</strong> The same models caught nothing on Thursday and nearly everything on Friday, when the attacks
        resembled earlier ones. Nothing tells you beforehand which day it will be.
      </p>
      <p className="reading">
        <strong>What counts is that it keeps learning.</strong> The deep network that learned once caught {percent(thursday("network"), 0)} on Thursday. One of the same size
        catches {percent(thursday("always"), 0)} if it keeps learning, although it starts the day with only 1,000 connections.
      </p>
      <p className="reading">
        <strong>Our idea works in both.</strong> It decides when to learn, not what does the learning. In the deep network it learns from {percent(networkLearns("our rule", DAYS.map((d) => d.day)), 0)} of
        the traffic, needs {Math.round(time("our rule"))} µs instead of {Math.round(time("always"))}, and makes {whole(mistakes("our rule"))} mistakes a day instead of {whole(mistakes("always"))}. Our small tree
        makes {whole(mistakes("tree"))}, so the deep network is the one on the Live page.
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

  return (
    <div className="story results">
      <header className="opening plain-opening">
        <h1>The same attacks caught, with {lessTime(small.sides.effort.us!, small.sides.joint.us!)} computing time</h1>
        <p className="lead">
          Tested on Thursday and Friday of a recorded week: 909,633 connections, on two days we did not use while building it.
          The {lessTime(small.sides.effort.us!, small.sides.joint.us!)} is against the rules from our own review paper.
        </p>
      </header>

      <section>
        <div className="section-top">
          <h2>Four approaches, the same traffic</h2>
          <div className="switch" role="group" aria-label="Device size">
            {DEVICES.map((d) => <button type="button" key={d.tier} aria-pressed={tier === d.tier} onClick={() => setTier(d.tier)}>{d.label}<small>{d.like}</small></button>)}
          </div>
        </div>
        <ComparisonTable data={data} order={ORDER} detail />
        <p className="reading">
          {frozen && (
            <>
              <strong>Why keep learning?</strong> The detector that learned once had every earlier day to learn from. It caught{" "}
              {percent(onceCaught("friday", "Portscan"), 0)} of Friday’s port scan, because Thursday had a similar one. It caught {percent(onceCaught("friday", "DDoS"))} of
              Friday’s DDoS and {percent(onceCaught("thursday"))} of Thursday’s attacks, because it had seen nothing like them. Bigger models are further down.
            </>
          )}
        </p>
        <p className="reading">
          <strong>Why not always?</strong> Learning from everything ran {limitWords(incremental.us!, data.limitUs)}, the paper’s rules {limitWords(joint!.us!, data.limitUs)}, and ours {limitWords(effort.us!, data.limitUs)}.
        </p>
        <p className="reading"><a href={href({ page: "demo" })}>Replay one afternoon of it, minute by minute</a></p>
        <p className="source">
          Averages of the two days. Computing times come from one laptop (Apple M1, 12 November 2026), with the device’s limit imitated
          in software. Another computer gives other times; what counts is each approach against the others. Source: <a href={report("heldout")}>held-out report</a>
          {frozen && <> and <a href={report("learn_once")}>learn-once report</a></>}.
        </p>
      </section>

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
            Attacks come in long bursts. A detector that just repeats the last right answer, without looking at the connection, is
            right {percent(num(copyWeek?.accuracy))} of the time. So a high accuracy proves nothing here.
          </p>
          <p>
            We count mistakes instead. Repeating the last answer makes {whole(copyMistakes)} mistakes a day. Ours makes {whole(small.sides.effort.mistakes)}.
          </p>
        </div>
      </section>

      <LiveResults />
      <NoAnswers />
      <BiggerModels />
      <TimeSpent />

      <section>
        <h2>What these results do not show</h2>
        <ul className="limits-list">
          <li><strong>No real device.</strong> The time limit is our assumption, imposed in software on a laptop. Energy use was not measured.</li>
          <li><strong>One recorded lab, one practice network.</strong> The week was recorded in a research lab in 2017: real attack tools, and programs that imitate office users. The live traffic is real too, but inside one laptop, and we wrote the attacks.</li>
          <li><strong>Not a new learning algorithm.</strong> Decision trees and neural networks are standard methods. What is ours decides when they learn, and when to ask a person.</li>
          <li><strong>Not the most accurate detector there is.</strong> The deep network makes fewer mistakes than our small tree. So does a forest of trees that keeps learning, at six times the computing time or more.</li>
          <li><strong>Slow and rare attacks are mostly missed</strong>, by every approach here.</li>
        </ul>
      </section>

      <NextLink from="results" />
    </div>
  );
}
