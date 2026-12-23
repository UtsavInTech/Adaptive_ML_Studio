/** Results: the claim, the evidence, and what it does not show. Every number is read from a saved
 *  report (lib/reports.ts); the sentences around them are the team's reading. */

import { useState } from "react";

import ComparisonTable from "../components/ComparisonTable";
import NextLink from "../components/NextLink";
import { APPROACHES, type Approach } from "../lib/names";
import { REPORTS, onceCaught } from "../lib/reports";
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

function LateAnswers() {
  const at = (day: string, mode: string) => REPORTS.checks.find((r) => r.day === day && r.mode === mode);
  const rows = DAYS.map(({ day, label }) => ({
    label,
    onTime: num(REPORTS.heldout.find((r) => r.setting === day && r.method === "incremental" && r.tier === "small_sim")?.recall),
    late: num(at(day, "late")?.recall), helped: num(at(day, "late + person")?.recall), questions: num(at(day, "late + person")?.questions),
  }));
  if (rows.some((r) => r.onTime == null || r.late == null || r.helped == null)) return null;
  return (
    <section>
      <h2>The weak spot: in real life, the right answer comes late</h2>
      <p className="intro">
        After each guess, these tests tell the detector at once whether it was right. A real network does not. We made the answers
        arrive one hour late, and learning almost stopped working. Then we let it ask a person about a few connections it did not
        recognise, and use each answer for similar ones.
      </p>
      <table className="late">
        <thead><tr><th scope="col">Attacks caught</th>{rows.map((r) => <th scope="col" key={r.label}>{r.label}</th>)}</tr></thead>
        <tbody>
          {([["Answers at once", "onTime"], ["Answers an hour late", "late"], ["An hour late, and it asks a person", "helped"]] as const).map(([name, key]) => (
            <tr key={key} className={key}>
              <th scope="row">{name}</th>
              {rows.map((r) => (
                <td key={r.label}>
                  <div className="meter-cell"><span className="bar"><i className="fill" style={{ width: `${r[key]! * 100}%` }} /></span><b>{percent(r[key], key === "late" ? 1 : 0)}</b></div>
                  {key === "helped" && <small>{r.questions} questions in the day</small>}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        <strong>This is promising, not solved.</strong> The person was simulated and always right. When we made one answer in ten
        wrong, mistakes went up on every day, and on Tuesday two of three runs did worse than asking nobody. We also tested this
        with the detector that learns from everything, not yet with ours.
      </p>
      <p className="source">Source: <a href={report("checks")}>late answers report</a>. On average, asking works better than picking connections at random; that comparison is in research_testbed/research/human_checks.md.</p>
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
              Friday’s DDoS and {percent(onceCaught("thursday"))} of Thursday’s attacks, because those were new.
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

      <TimeSpent />
      <LateAnswers />

      <section>
        <h2>What these results do not show</h2>
        <ul className="limits-list">
          <li><strong>No real device.</strong> The time limit is our assumption, imposed in software on a laptop. Energy use was not measured.</li>
          <li><strong>One network, one week.</strong> The traffic was recorded in a research lab in 2017. The attacks were real tools; the everyday traffic came from programs that imitate office users.</li>
          <li><strong>Not a new learning algorithm.</strong> The detectors use standard methods. What is ours is the controller that decides how hard to work.</li>
          <li><strong>Not the most accurate detector there is.</strong> The best method we tested made about a third of the mistakes, but needed at least six times the computing time.</li>
          <li><strong>Very rare attacks are mostly missed</strong>, by every approach here.</li>
        </ul>
      </section>

      <NextLink from="results" />
    </div>
  );
}
