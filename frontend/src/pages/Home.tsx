/** Home: what the project is, in the time it takes to read one screen. The picture is a recorded live
 *  session on our laptop and the table is read from the saved reports; nothing here is an illustration. */

import ComparisonTable from "../components/ComparisonTable";
import NextLink from "../components/NextLink";
import { REPORTS } from "../lib/reports";
import { comparison, lessTime, limitWords, percent } from "../lib/results";
import { href } from "../lib/router";
import Lanes, { LanesKey } from "../watch/Lanes";
import data from "../watch/recorded.json";
import { stateAt, type Recorded } from "../watch/recorded";
import { percent as share, type WatchEvent } from "../watch/story";

const recording = data as unknown as Recorded;
/** The learning, and everything that happened for the first time: up to just before the first repeat. */
const again = recording.events.find((e, i) => recording.events.slice(0, i).some((x) => x.kind === e.kind));
const PICTURE = stateAt(recording, Math.min(179, (again?.from ?? 180) - 1));
const first = (kind: string): WatchEvent => stateAt(recording, recording.seconds).events!.find((e) => e.kind === kind)!;
const day = new Date(recording.recorded.utc).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

export default function Home() {
  const small = comparison(REPORTS.heldout, REPORTS.once, "small_sim");
  const guess = first("guess"), flood = first("flood");
  const missed = guess.seen + flood.seen - (guess.once.attack ?? 0) - (flood.once.attack ?? 0);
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
            <a className="btn primary lg" href={href({ page: "watch" })}>Watch it live on this laptop</a>
            <a className="btn lg" href={href({ page: "results" })}>See the results</a>
          </p>
        </div>
      </header>

      <figure className="stage-figure">
        <figcaption>
          <h2>On our laptop: the same real traffic, two detectors</h2>
          <p>
            Both are deep networks of the same size. The first studied 2.1 million recorded connections and then stopped learning. It
            missed {share(missed, guess.seen + flood.seen)} of the password guessing and the flood. Ours had watched this laptop for less than a minute, and asked a person when it was unsure.
          </p>
        </figcaption>
        <div className="stage-box"><Lanes state={PICTURE} /></div>
        <LanesKey />
        <p className="small">Recorded on {day}. The attacks were our own and could not leave the laptop.</p>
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
          <ol className="did four">
            <li><strong>We started from our own review paper.</strong> It proposed five rules for detectors that must adapt on small devices, and said they were still untested.</li>
            <li><strong>We tested the rules</strong> on 2.1 million recorded connections. They caught {percent(small.sides.joint.caught)} of the attacks, but needed {limitWords(small.sides.joint.us!, small.limitUs).replace(" over the limit", "")} more time than the device allows.</li>
            <li><strong>We designed our own controller.</strong> It caught {percent(small.sides.effort.caught)} with {lessTime(small.sides.effort.us!, small.sides.joint.us!)} computing time than the rules.</li>
            <li><strong>We took it off the recording.</strong> It now reads real network traffic on a laptop, with a neural network that learns by the same idea. Nobody gives it the right answers there, so it asks a person about what is new.</li>
          </ol>
        </section>
      )}

      <section>
        <h2>What it cannot do yet</h2>
        <ul className="limits-list">
          <li><strong>Work without a person.</strong> On the recorded days it is told the right answer after each guess. Live, somebody has to answer its questions, and one wrong answer can let many attacks through before it asks again.</li>
          <li><strong>Prove itself on a real network.</strong> Live, it has only watched a practice network inside one laptop, with programs as visitors. No college or company network has used it, and no router or Raspberry Pi has run it.</li>
          <li><strong>Catch attacks that are slow or rare.</strong> One wrong password every few seconds looks like an ordinary visitor. In the recorded week it mostly misses the kinds with fewer than about 100 connections.</li>
        </ul>
      </section>

      <NextLink from="home" />
    </div>
  );
}
