/** Uncovers a run block by block at a steady pace, so that it can be followed and paused. */

import { useEffect, useState } from "react";

export function usePlayback(ready: number, blocksPerSecond: number, start = 0, running = false) {
  const [shown, setShown] = useState(start);
  const [playing, setPlaying] = useState(running);
  useEffect(() => {
    if (!playing || ready === 0) return;
    let frame = 0;
    let last = performance.now();
    const step = (now: number) => {
      const seconds = Math.min(0.25, (now - last) / 1000); // a hidden tab does not jump ahead
      last = now;
      setShown((value) => Math.min(ready, value + seconds * blocksPerSecond));
      frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [playing, ready, blocksPerSecond]);
  return { shown, setShown, playing, setPlaying };
}
