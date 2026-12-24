/** Below the live demo: how it learns when nobody gives it the right answer, and how well that works.
 *  Every number is read from the saved reports. */

import Meter from "../components/Meter";
import { REPORTS, learningMinutes, liveShare, liveVisits } from "../lib/reports";
import { num, percent, whole } from "../lib/results";
import { href } from "../lib/router";

const DAYS = [{ day: "thursday", label: "Thursday" }, { day: "friday", label: "Friday" }];
const report = (name: string) => href({ page: "testbed", report: name });

const STEPS = [
  { title: "The first minute is normal", text: "Someone starts it at a quiet moment. From the first 250 connections it learns what ordinary traffic looks like on this network." },
  { title: "Something new gathers", text: "One odd connection is nothing. When 15 come together that resemble nothing it knows, it stops and looks. For the detector this is a drift." },
  { title: "It asks one question", text: "“One computer tried 15 doors in half a second, and all were refused. Is this an attack?” A person says yes or no." },
  { title: "It learns from the answer", text: "It learns every connection of that kind, and practises ordinary ones along with them so that it does not forget those. Next time it needs no help." },
];

export function HowItLearns() {
  return (
    <>
      <section>
        <h2>Here, nobody tells it the right answer</h2>
        <p className="intro">In the tests on recorded data, the right answer follows each guess. On a live network it does not come at all, so ours asks a person, and asks as little as it can.</p>
        <ol className="loop">
          {STEPS.map((step) => <li key={step.title}><strong>{step.title}</strong><p>{step.text}</p></li>)}
        </ol>
      </section>
      <section className="split">
        <div>
          <h2>Why it also looks at the sender</h2>
          <p>
            One wrong password looks exactly like one ordinary login. Only the crowd gives the attack away: a visitor opens about five
            connections in ten seconds, an attacker a hundred. So next to the 83 measurements of a connection, the live detector counts how many its
            sender made, to how many doors, and how many were refused.
          </p>
          <p>Without those three numbers it caught no password guessing at all. It never uses the sender’s address: every practice attack comes from a new one.</p>
        </div>
        <div>
          <h2>What if the person is wrong?</h2>
          <p>
            It believes the answer, but not for ever. If something it was told is normal suddenly comes 20 times as often, it asks again. An answer can also
            be changed at any time. Then it throws away what it learned and learns again from the same connections, which takes less than a second.
          </p>
          <p>A connection it had to decide by itself is never used for learning. A guess is not a fact.</p>
        </div>
      </section>
    </>
  );
}

const ATTACKS = ["Port scan", "Password guessing", "Request flood"];

export function LiveResults() {
  const ours = liveVisits("ours"), once = liveVisits("learn once");
  const rounds = REPORTS.live[0]?.rounds;
  const usual = learningMinutes(1), busy = learningMinutes(4);
  if (!ours || !once || !usual || !busy) return null;
  return (
    <section>
      <h2>How well it did on this laptop</h2>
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
      <p className="reading">
        <strong>It matters who visits while it learns.</strong> In one session a very busy visitor hid the password guessing: ours caught only 31% of it the second time. We
        have repaired that, and tried {usual.learningTimes} different learning times: {percent(usual.mean, 0)} on average, {percent(usual.lowest, 0)} at worst. With visitors four times as busy
        it still catches {percent(busy.mean, 0)}.
      </p>
      <p className="source">The person was simulated here: right answers, 6 seconds after each question, three questions a round. Source: <a href={report("live")}>live report</a>.</p>
    </section>
  );
}

export function NoAnswers() {
  const at = (day: string, mode: string) => num(REPORTS.checks.find((r) => r.day === day && r.mode === mode)?.recall);
  const lab = (day: string) => REPORTS.lab.find((r) => r.day === day);
  const now = (day: string) => REPORTS.labNow.find((r) => r.day === day);
  const rows = [
    { name: "It learns the right answer at once", said: "As on the Results page", cells: DAYS.map(({ day }) => num(REPORTS.heldout.find((r) => r.setting === day && r.method === "effort" && r.tier === "small_sim")?.recall)), who: "effort" as const },
    { name: "An hour late", said: "Learning from everything", cells: DAYS.map(({ day }) => at(day, "late")), who: "all" as const },
    { name: "Never. It asks a person", said: "The live detector, first version", cells: DAYS.map(({ day }) => num(lab(day)?.caught_share)), who: "effort" as const },
  ];
  if (rows.some((r) => r.cells.some((c) => c == null))) return null;
  const false_ = DAYS.map(({ day }) => num(lab(day)!.false_share) ?? 0);
  return (
    <section>
      <h2>The same detector on the recorded days, without any answers</h2>
      <p className="intro">
        On the recorded days a detector is told after each guess whether it was right. A real network does not do that. So we ran the live
        detector on the same two days without telling it anything. It could only ask a person.
      </p>
      <table className="late two-days">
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
        comes 20 times as often. The detector on this page has that rule and catches {percent(num(now("thursday")?.caught_share), 0)} on Thursday and {percent(num(now("friday")?.caught_share), 0)} on
        Friday. Thursday gave us the idea, so that is no fair test of it any more.
      </p>
      <p>
        <strong>What it costs:</strong> a person at the screen, and false alarms on {percent(false_[0], 2)} and {percent(false_[1], 2)} of normal connections. The person was simulated.
      </p>
      <p className="source">Source: <a href={report("live")}>live report</a> and <a href={report("checks")}>late answers report</a>.</p>
    </section>
  );
}
