/** Home: the problem, our answer and the evidence, in the time it takes to read one page. The picture is a
 *  recorded afternoon and every number is read from the saved reports; nothing here is an illustration. */

import { useState } from "react";

import ComparisonTable from "../components/ComparisonTable";
import NextLink from "../components/NextLink";
import DriftFigure from "../demo/DriftFigure";
import { REPORTS, stepTimes } from "../lib/reports";
import { comparison, lessTime, limitWords, percent } from "../lib/results";
import { href } from "../lib/router";

export default function Home() {
  const small = comparison(REPORTS.heldout, REPORTS.once, "small_sim");
  const everything = stepTimes("incremental"), rules = stepTimes("joint");
  const [asked, setAsked] = useState(0);
  return (
    <div className="story home">
      <header className="opening">
        <h1>A model that keeps up with concept drift, on a device too small to learn all the time</h1>
        <div>
          <p className="lead">
            Real data keeps changing. This is called concept drift, and it makes a trained model wrong. Learning from everything keeps the
            model right, but needs more computing time than a small device has. Ours works hard only when something changes.
          </p>
          <p className="actions">
            <button type="button" className="btn primary lg" onClick={() => setAsked(asked + 1)}>See drift happen</button>
            <a className="btn lg" href={href({ page: "results" })}>See the results</a>
          </p>
        </div>
      </header>

      <DriftFigure asked={asked} />

      {small && (
        <section>
          <h2>Three ways to live with drift</h2>
          <p className="intro">
            Measured over two full days, each with attacks that the days before did not have. Only ours both keeps up and stays inside the time a
            small device has.
          </p>
          <ComparisonTable data={small} order={["static", "incremental", "effort"]} />
        </section>
      )}

      {small?.sides.joint && everything && rules && (
        <section>
          <h2>What we did</h2>
          <ol className="did four">
            <li><strong>We reviewed the research.</strong> Our review paper compared 20 studies. None of them reports what every step of such a system costs. The paper proposed five rules for adapting on a small device, still untested.</li>
            <li><strong>We built it and tested the rules</strong> on recorded network traffic. They kept up with drift, but needed {limitWords(small.sides.joint.us!, small.limitUs).replace(" over the limit", "")} more time than the device allows.</li>
            <li><strong>We measured every step.</strong> Preparing the data and learning take {percent((everything.prepare + everything.learn) / everything.total, 0)} of the time. Checking for drift takes about {percent(rules.drift / rules.total, 0)}.</li>
            <li><strong>We designed our own controller.</strong> It decides how much work each piece of data gets. It caught {percent(small.sides.effort.caught)} of the attacks, like the rules, with {lessTime(small.sides.effort.us!, small.sides.joint.us!)} computing time.</li>
          </ol>
        </section>
      )}

      <section>
        <h2>What it cannot do yet</h2>
        <ul className="limits-list">
          <li><strong>Prove itself on a real small device.</strong> The time limit is imitated on a laptop. Energy was not measured.</li>
          <li><strong>Work without the right answers.</strong> In the tests it is told the right answer after each guess. On a live network nobody tells it, so our live demo has to ask a person.</li>
          <li><strong>Save time on every kind of data.</strong> It pays where one piece of data has many measurements, as in network traffic. On two small datasets it kept up with fast and slow drift, but saved no time.</li>
          <li><strong>Catch what is very rare.</strong> It mostly misses the kinds of attack with fewer than about 100 connections in the week.</li>
        </ul>
      </section>

      <NextLink from="home" />
    </div>
  );
}
