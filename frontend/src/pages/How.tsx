/** How it works: what drift is, the pipeline from our review paper, its five rules, and the controller we
 *  designed. For someone who has never heard of learning on a stream. The technical reference
 *  (pages/Method.tsx) stays available under Advanced. */

import Meter from "../components/Meter";
import NextLink from "../components/NextLink";
import { REPORTS, levels, onceCaught, type Levels } from "../lib/reports";
import { comparison, limitWords, percent } from "../lib/results";
import { href } from "../lib/router";

/** The same frozen model, three attacks: what drift does to it. */
const DRIFTS = [
  { came: "Thursday: a port scan", why: "The first one of the week", day: "thursday", attack: "Infiltration - Portscan" },
  { came: "Friday: another port scan", why: "Similar to Thursday’s", day: "friday", attack: "Portscan" },
  { came: "Friday: a DDoS", why: "New again", day: "friday", attack: "DDoS" },
];

const PIPELINE = [
  { title: "Prepare", text: "A connection is described by 83 measurements, such as how long it lasted. They are brought to a common scale that follows the data." },
  { title: "Select", text: "Only the measurements that help most go on. This is called online feature selection." },
  { title: "Predict", text: "The model says “normal” or “attack” straight away." },
  { title: "Check for drift", text: "It is told the right answer. An alarm watches whether its mistakes are rising." },
  { title: "Learn", text: "The model adjusts itself. After a drift, a fresh one can take its place." },
];

const RULES = [
  { name: "R1", when: "There is drift, and enough time and memory", does: "Adapt the model" },
  { name: "R2", when: "There is drift, but time or memory is short", does: "Adapt in a lighter way" },
  { name: "R3", when: "It takes too long", does: "Use fewer measurements, or a simpler model" },
  { name: "R4", when: "Accuracy has fallen, and there is time", does: "Learn harder, or train again" },
  { name: "R5", when: "Memory runs full", does: "Make the model smaller" },
];

const LEVELS: { key: keyof Levels; name: string; when: string; does: string }[] = [
  { key: "low", name: "Low", when: "Its recent guesses were right and nothing is changing", does: "Learns from every hard connection, but from only 1 easy one in 20" },
  { key: "medium", name: "Medium", when: "A few mistakes, or some changes", does: "Learns from every hard connection, and from 1 easy one in 10" },
  { key: "full", name: "Full", when: "Mistakes rise, or the data changes", does: "Learns from every connection" },
];

const WORDS = [
  { term: "Concept drift", text: "The data changes, so what the model learned earlier no longer fits. A new kind of attack is one example." },
  { term: "Data stream", text: "Data that never ends and arrives piece by piece. A model on a stream has to learn as it goes." },
  { term: "Latency", text: "The time one connection takes. We always count the learning too, not only the prediction." },
  { term: "Time limit, or budget", text: "How long the device may spend on one connection, on average." },
  { term: "Incremental learning", text: "Learning from one new example at a time, without going back over all the old ones." },
  { term: "ADWIN", text: "The drift alarm. It rings when the model’s own mistakes start to rise. A standard method." },
  { term: "Hoeffding tree", text: "The model in our tests: a decision tree that learns from one example at a time. A standard method." },
  { term: "Label", text: "The right answer for a connection: normal or attack." },
  { term: "Held-out days", text: "Days kept aside while building, and used only for the final test." },
  { term: "Connection", text: "One conversation between two computers, from hello to goodbye. Opening a web page makes a few." },
  { term: "False alarm", text: "Normal traffic called an attack by mistake." },
  { term: "µs", text: "A microsecond: one millionth of a second." },
];

export default function How() {
  const days = (["thursday", "friday"] as const).map((day) => levels(day)).filter((l): l is Levels => !!l);
  const all = days.reduce((sum, l) => sum + l.low + l.medium + l.full, 0);
  const part = (key: keyof Levels) => (all ? days.reduce((sum, l) => sum + l[key], 0) / all : null);
  const small = comparison(REPORTS.heldout, REPORTS.once, "small_sim");
  return (
    <div className="story how">
      <header className="opening plain-opening">
        <h1>It works hard only when something changes</h1>
        <p className="lead">
          Most of the time nothing changes, and learning from all of it wastes the little time a small device has. So ours watches for signs of
          drift and decides, for each connection, how much work to do.
        </p>
      </header>

      <section>
        <h2>What concept drift does to a model</h2>
        <p className="intro">
          A model learns a pattern from its data. When the pattern changes, what it learned no longer fits. Here is one model that learned from all
          the days before and then stopped learning.
        </p>
        <table className="late">
          <thead><tr><th scope="col">What came</th><th scope="col">Attacks it caught</th></tr></thead>
          <tbody>
            {DRIFTS.map((d) => (
              <tr key={d.came}>
                <th scope="row">{d.came}<small>{d.why}</small></th>
                <td><Meter share={onceCaught(d.day, d.attack)} who="static" digits={1} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="reading">So it is not enough to train a model well once. It has to notice the change and adapt, while the data keeps coming.</p>
      </section>

      <section>
        <h2>One pipeline, five steps</h2>
        <p className="intro">Our review paper drew this pipeline and left it untested. We built it. Every connection passes through it, and every step costs time.</p>
        <ol className="loop five">
          {PIPELINE.map((step) => <li key={step.title}><strong>{step.title}</strong><p>{step.text}</p></li>)}
        </ol>
      </section>

      <section>
        <h2>The five rules from our review paper</h2>
        <p className="intro">The paper proposed them for a system that has to adapt on a small device. Nobody had tried them.</p>
        <div className="scroll">
          <table className="dial rules">
            <thead><tr><th scope="col">Rule</th><th scope="col">When</th><th scope="col">What it does</th></tr></thead>
            <tbody>
              {RULES.map((rule) => <tr key={rule.name}><th scope="row">{rule.name}</th><td>{rule.when}</td><td>{rule.does}</td></tr>)}
            </tbody>
          </table>
        </div>
        {small?.sides.joint && (
          <p className="reading">
            <strong>What we found.</strong> The rules keep up with drift. But they only react: to a drift, or to a limit that has already been passed.
            In between, the model still learns from every connection, and that is where the time goes. The rules
            ran {limitWords(small.sides.joint.us!, small.limitUs)}.
          </p>
        )}
      </section>

      <section>
        <h2>Our controller chooses the effort for each connection</h2>
        <p className="intro">
          It watches three signs of drift: its own recent mistakes, the drift alarm, and how often the data switches between normal and attack. This
          choice is what we designed. Everything else is a standard method.
        </p>
        <div className="scroll">
          <table className="dial">
            <thead><tr><th scope="col">Effort</th><th scope="col">When</th><th scope="col">What it does</th><th scope="col">Share of connections, Thursday and Friday</th></tr></thead>
            <tbody>
              {LEVELS.map((level) => (
                <tr key={level.key} className={level.key}>
                  <th scope="row">{level.name}</th>
                  <td>{level.when}</td>
                  <td>{level.does}</td>
                  <td><div className="meter-cell"><span className="bar"><i className="fill" style={{ width: `${(part(level.key) ?? 0) * 100}%` }} /></span><b>{percent(part(level.key), 0)}</b></div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="split">
        <div>
          <h2>What keeps it inside the limit</h2>
          <p>
            A price on computing time. If it has been spending more than the device allows, the price goes up, and only connections that really need
            effort get it. If it has been spending less, the price falls and it can afford more.
          </p>
          <p>
            Our paper asked for the best balance between accuracy and cost (Section 6.3), and left open how to find it. This price is our answer.
          </p>
          <p>
            It matters when the effort is spent. Spread evenly, the same effort made far more mistakes: 2,765 against 1,660 on
            Wednesday. <a href={href({ page: "testbed", report: "effort" })}>Source</a>
          </p>
        </div>
        <div>
          <h2>Where the time limit comes from</h2>
          <p>
            It is our assumption. We imagined a small device that sees 5,000 connections a second and may use half of its processor
            for this. That leaves 100 µs for each one. For a very small device we allowed half of that.
          </p>
          <p>The limit was imposed in software on a laptop. A real device may need another value.</p>
        </div>
      </section>

      <section>
        <h2>The idea works in another model too</h2>
        <p>
          In these tests a small decision tree does the learning. We also put the idea into a deep network. After a mistake it learns from
          everything. Once it has been right many times in a row, it learns from only 1 block of connections in 20. The <a href={href({ page: "results" })}>Results</a> page
          compares the two, and the <a href={href({ page: "watch" })}>Live demo</a> runs the deep network on this laptop’s own traffic.
        </p>
      </section>

      <section>
        <h2>Words you will hear</h2>
        <dl className="words">
          {WORDS.map((word) => <div key={word.term}><dt>{word.term}</dt><dd>{word.text}</dd></div>)}
        </dl>
      </section>

      <section>
        <h2>For experts</h2>
        <p className="intro">
          The <a href={href({ page: "method" })}>technical reference</a> covers every component, how each number is measured, and the
          papers behind it. The <a href={href({ page: "advanced" })}>Advanced</a> page has the tools for running your own tests.
        </p>
      </section>

      <NextLink from="how" />
    </div>
  );
}
