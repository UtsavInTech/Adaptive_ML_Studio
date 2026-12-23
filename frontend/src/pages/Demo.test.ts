import { describe, expect, it } from "vitest";

import recording from "../demo/friday.json";
import { DETECTORS, blocksReady, tracksFromBlocks, type DemoFile } from "../demo/replay";
import { applyMessage, store } from "../lib/live";

const demo = recording as unknown as DemoFile;
const block = (start: number) => ({ start, n: 100, tp: 1, fn: 0, fp: 0, tn: 99, service_mean_ns: 1000 });

describe("a live run's last blocks", () => {
  it("are counted although the run reports its last row before they arrive", () => {
    (globalThis as { requestAnimationFrame?: unknown }).requestAnimationFrame ??= () => 1;
    applyMessage({ type: "run_started", name: demo.name, config: demo.config });
    const send = (starts: number[]) => applyMessage({ type: "blocks", engine: starts.map((s) => ({ start: s, n: 100 })), blocks: Object.fromEntries(DETECTORS.map((d) => [d, starts.map(block)])) });
    const watched = () => DETECTORS.map((d) => store.blocks[d]?.length ?? 0).join();
    send([12000, 12100]);
    applyMessage({ type: "status", lifecycle: "summarizing", sample: 12300, total: 12300 });
    const before = watched();
    send([12200]);
    expect(watched()).not.toBe(before); // what the page watches must change
    expect(blocksReady(tracksFromBlocks(store.blocks as never, 12000))).toBe(3);
  });
});
