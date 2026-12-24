/** How it works, for someone who has never heard of machine learning on a stream. The technical
 *  reference (pages/Method.tsx) stays available under Advanced. */

import NextLink from "../components/NextLink";
import { levels, type Levels } from "../lib/reports";
import { percent } from "../lib/results";
import { href } from "../lib/router";

const LOOP = [
  { title: "A connection arrives", text: "Someone opens a page, sends a file or attacks a server. We describe it with 83 measurements, such as how long it lasted and how much was sent." },
  { title: "Guess", text: "The detector says “normal” or “attack” straight away." },
  { title: "Check", text: "It is told the right answer and counts its mistake, if it made one." },
  { title: "Learn", text: "It adjusts itself, so that it does better on the next one like it." },
];

const LEVELS: { key: keyof Levels; name: string; when: string; does: string }[] = [
  { key: "low", name: "Low", when: "Its recent guesses were right and nothing is changing", does: "Learns from every hard connection, but from only 1 easy one in 20" },
  { key: "medium", name: "Medium", when: "A few mistakes, or some changes", does: "Learns from every hard connection, and from 1 easy one in 10" },
  { key: "full", name: "Full", when: "Mistakes rise, or the traffic changes", does: "Learns from every connection" },
];

const LIVE = [
  { title: "The first minute is normal", text: "Someone starts it at a quiet moment. From the first 250 connections it learns what ordinary traffic looks like on this network." },
  { title: "Something new gathers", text: "One odd connection is nothing. When 15 come together that resemble nothing it knows, it stops and looks." },
  { title: "It asks one question", text: "“One computer tried 15 doors in half a second, and all were refused. Is this an attack?” A person says yes or no." },
  { title: "It learns from the answer", text: "It learns every connection of that kind, and practises ordinary ones along with them so that it does not forget those. Next time it needs no help." },
];

const WORDS = [
  { term: "Connection", text: "One conversation between two computers, from hello to goodbye. Opening a web page makes a few." },
  { term: "Packet", text: "A connection travels in small pieces. The live detector keeps each piece’s size, time and addresses, never its content." },
  { term: "Port", text: "A numbered door of a computer. A website usually answers at door 80. A port scan knocks on many doors to find an open one." },
  { term: "Concept drift", text: "The traffic changes, so what the detector learned earlier no longer fits. A new kind of attack is one example." },
  { term: "False alarm", text: "Normal traffic called an attack by mistake." },
  { term: "Label", text: "The right answer for a connection: normal or attack." },
  { term: "Hoeffding tree", text: "The detector in the recorded tests: a decision tree that learns from one example at a time, without storing old ones. A standard method." },
  { term: "Neural network", text: "The detector on the Live page: layers of simple sums with 55,000 adjustable weights. After a mistake the weights move a little. Also a standard method." },
  { term: "ADWIN", text: "An alarm that rings when the detector’s own mistakes start to rise. Also a standard method." },
  { term: "Held-out days", text: "Days kept aside while building, and used only for the final test." },
  { term: "Time limit, or budget", text: "How long the device may spend on one connection, on average." },
  { term: "µs", text: "A microsecond: one millionth of a second." },
];

export default function How() {
  const days = (["thursday", "friday"] as const).map((day) => levels(day)).filter((l): l is Levels => !!l);
  const all = days.reduce((sum, l) => sum + l.low + l.medium + l.full, 0);
  const part = (key: keyof Levels) => (all ? days.reduce((sum, l) => sum + l[key], 0) / all : null);
  return (
    <div className="story how">
      <header className="opening plain-opening">
        <h1>It works hard only when something changes</h1>
        <p className="lead">
          Most traffic is easy and looks like what came before. Learning from all of it wastes the little time a small device
          has. So ours watches for signs of change and decides, connection by connection, how much work to do.
        </p>
      </header>

      <section>
        <h2>Every detector that learns repeats four steps</h2>
        <ol className="loop">
          {LOOP.map((step) => <li key={step.title}><strong>{step.title}</strong><p>{step.text}</p></li>)}
        </ol>
      </section>

      <section>
        <h2>Ours chooses how much effort each connection gets</h2>
        <p className="intro">This choice is what we designed. Everything else is a standard method.</p>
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
        <p className="reading">
          <strong>The idea is not tied to one kind of detector.</strong> The table is from the recorded tests, where a small decision tree learns. On the Live
          page a neural network learns, and it does the same with two levels. After a mistake, or an answer from you, it learns from everything. Once it has
          been right 500 times in a row, it calms down and learns from only 1 block of connections in 20.
        </p>
      </section>

      <section>
        <h2>Live, nobody tells it the right answer</h2>
        <p className="intro">On the recorded days the right answer follows each guess. On a real network it does not come at all, so ours asks a person, and asks as little as it can.</p>
        <ol className="loop">
          {LIVE.map((step) => <li key={step.title}><strong>{step.title}</strong><p>{step.text}</p></li>)}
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

      <section className="split">
        <div>
          <h2>What keeps it inside the limit</h2>
          <p>
            A price on computing time. If the detector has been spending more than the device allows, the price goes up, and only
            connections that really need effort get it. If it has been spending less, the price falls and it can afford more.
          </p>
          <p>
            The same idea with effort spread evenly made far more mistakes at the same cost: 2,765 against 1,660 on Wednesday. It
            matters when the effort is spent. <a href={href({ page: "testbed", report: "effort" })}>Source</a>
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
