/** Home: what the project is, in the time it takes to read one screen. The picture is a recording of a
 *  real run and the table is read from the saved reports; nothing here is an illustration. */

import ComparisonTable from "../components/ComparisonTable";
import NextLink from "../components/NextLink";
import recording from "../demo/friday.json";
import Stage, { StageKey } from "../demo/Stage";
import { blocksReady, stretches, totals, type DemoFile } from "../demo/replay";
import { REPORTS } from "../lib/reports";
import { comparison, lessTime, limitWords, percent, whole } from "../lib/results";
import { href } from "../lib/router";

const demo = recording as unknown as DemoFile;
const END = blocksReady(demo.tracks);
const NEW = stretches(demo).find((s) => s.key === "new")!.first;

export default function Home() {
  const small = comparison(REPORTS.heldout, REPORTS.once, "small_sim");
  const frozen = totals(demo.tracks.static, NEW, END), ours = totals(demo.tracks.effort, NEW, END);
  return (
    <div className="story home">
      <header className="opening">
        <h1>A cyber-attack detector that keeps learning, on a device too small to learn all the time</h1>
        <div>
          <p className="lead">
            Attacks change. A detector that learned once misses the new ones. A detector that learns from every connection
            needs more computing time than a small device has. Ours works hard only when something changes.
          </p>
          <p className="actions">
            <a className="btn primary lg" href={href({ page: "demo" })}>Watch it meet a new attack</a>
            <a className="btn lg" href={href({ page: "results" })}>See the results</a>
          </p>
        </div>
      </header>

      <figure className="stage-figure">
        <figcaption>
          <h2>Friday, 15:56: an attack none of them had seen</h2>
          <p>
            Each row is one detector watching the same traffic. The one that had stopped learning missed {whole(frozen.missed)} attack
            connections. Ours missed {whole(ours.missed)}.
          </p>
        </figcaption>
        <div className="stage-box"><Stage demo={demo} tracks={demo.tracks} shown={END} /></div>
        <StageKey />
      </figure>

      {small && (
        <section>
          <h2>Three ways to run a detector</h2>
          <p className="intro">
            Measured over two full days of traffic. Only ours both catches the attacks and stays inside what a small device can do.
          </p>
          <ComparisonTable data={small} order={["static", "incremental", "effort"]} />
        </section>
      )}

      {small?.sides.joint && (
        <section>
          <h2>What we did</h2>
          <ol className="did">
            <li><strong>We started from our own review paper.</strong> It proposed five rules for detectors that must adapt on small devices, and said they were still untested.</li>
            <li><strong>We tested the rules</strong> on 2.1 million recorded connections. They caught {percent(small.sides.joint.caught)} of the attacks, but needed {limitWords(small.sides.joint.us!, small.limitUs).replace(" over the limit", "")} more time than the device allows.</li>
            <li><strong>We designed our own controller.</strong> It caught {percent(small.sides.effort.caught)} with {lessTime(small.sides.effort.us!, small.sides.joint.us!)} computing time than the rules.</li>
          </ol>
        </section>
      )}

      <section>
        <h2>What it cannot do yet</h2>
        <ul className="limits-list">
          <li><strong>Work without being told the right answer.</strong> In these tests it learns the truth right after each guess. In real life the truth comes late, and then it does much worse. <a href={href({ page: "results" })}>We tested a way around this.</a></li>
          <li><strong>Prove itself on a real device.</strong> A laptop imitated the small device’s time limit. No router or Raspberry Pi has run it.</li>
          <li><strong>Catch very rare attacks.</strong> It mostly misses the kinds with fewer than about 100 connections in the week.</li>
        </ul>
      </section>

      <NextLink from="home" />
    </div>
  );
}
