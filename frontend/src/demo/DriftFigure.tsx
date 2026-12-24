/** Home's picture: a recorded afternoon with a drift in the middle of it. It is complete at first. Played,
 *  it starts from the left, with a sentence for every stretch. */

import { useEffect, useRef, useState } from "react";

import { href } from "../lib/router";
import recording from "./friday.json";
import { usePlayback } from "./playback";
import Stage, { StageKey } from "./Stage";
import { blocksReady, clockAt, story, verdict, type DemoFile } from "./replay";

const demo = recording as unknown as DemoFile;
const TOTAL = blocksReady(demo.tracks);
const BLOCKS_PER_SECOND = 12;
const begins = clockAt(demo.clock, demo.phases.find((p) => p.key === "new")!.from);
const FIRST = {
  title: "One afternoon, and a drift in the middle of it",
  text: `Real traffic of a research network, ${demo.date}. At ${begins} a new kind of attack begins. What the models learned before no longer fits: that is concept drift. We use network attacks as our example because it is known exactly when each one starts.`,
};

/** `asked` counts how often a visitor asked for it from elsewhere on the page. */
export default function DriftFigure({ asked }: { asked: number }) {
  const { shown, setShown, playing, setPlaying } = usePlayback(TOTAL, BLOCKS_PER_SECOND, TOTAL);
  const [touched, setTouched] = useState(false);
  const figure = useRef<HTMLElement>(null);
  const over = shown >= TOTAL;
  useEffect(() => { if (over) setPlaying(false); }, [over]);
  const play = (fromStart: boolean) => {
    if (fromStart) setShown(0);
    setTouched(true);
    setPlaying(true);
  };
  useEffect(() => {
    if (asked === 0) return;
    figure.current?.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    play(true);
  }, [asked]);

  const now = !touched ? FIRST : over ? verdict(demo, demo.tracks) : story(demo, demo.tracks, Math.max(1, Math.floor(shown)));
  return (
    <figure className="stage-figure drift-figure" ref={figure}>
      <figcaption>
        <h2 aria-live="polite">{now.title}</h2>
        <p>{now.text}</p>
      </figcaption>
      <div className="stage-box"><Stage demo={demo} tracks={demo.tracks} shown={shown} full /></div>
      <div className="drift-foot">
        <button type="button" className="btn" onClick={() => (playing ? setPlaying(false) : play(over))}>{playing ? "Pause" : over ? "Play it from the start" : "Continue"}</button>
        <StageKey />
      </div>
      <p className="small">
        A recording of a real run. The computing time includes the learning. <a href={href({ page: "demo" })}>Open it with a time slider and all numbers</a>
      </p>
    </figure>
  );
}
