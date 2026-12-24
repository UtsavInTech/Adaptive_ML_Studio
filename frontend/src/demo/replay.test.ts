import { describe, expect, it } from "vitest";

import recording from "./friday.json";
import {
  DETECTORS, blocksReady, clockAt, percent, smooth, story, stretchAt, stretches, timeWords, totals, tracksFromBlocks, verdict,
  type DemoFile, type Tracks,
} from "./replay";

const demo = recording as unknown as DemoFile;
const { warmup, block_size: size } = demo.config.evaluation;
const blocks = (demo.config.stream.length - warmup) / size;
const parts = stretches(demo);
const at = (key: string, plus = 0) => parts.find((p) => p.key === key)!.first + plus;

describe("the recording", () => {
  it("covers the whole run for all three detectors", () => {
    expect(blocksReady(demo.tracks)).toBe(blocks);
    for (const d of DETECTORS) for (const k of ["tp", "fn", "fp", "us"] as const) expect(demo.tracks[d][k]).toHaveLength(blocks);
  });

  it("shows every detector the same traffic: caught + missed is the same in every block", () => {
    for (let i = 0; i < blocks; i++) {
      const attacks = DETECTORS.map((d) => demo.tracks[d].tp[i] + demo.tracks[d].fn[i]);
      expect(new Set(attacks).size).toBe(1);
      for (const d of DETECTORS) expect(attacks[0] + demo.tracks[d].fp[i]).toBeLessThanOrEqual(size);
    }
  });

  it("has phases that cover the scored rows without gaps", () => {
    expect(demo.phases[0].from).toBe(warmup);
    expect(demo.phases.at(-1)!.to).toBe(demo.config.stream.length);
    demo.phases.slice(1).forEach((p, i) => expect(p.from).toBe(demo.phases[i].to));
    expect(parts[0].first).toBe(0);
    expect(parts.at(-1)!.end).toBe(blocks);
    parts.slice(1).forEach((p, i) => expect(p.first).toBe(parts[i].end));
  });

  it("puts every attack in an attack stretch: the normal traffic holds none", () => {
    const quiet = parts.find((p) => p.key === "quiet")!;
    expect(totals(demo.tracks.effort, quiet.first, quiet.end).attacks).toBe(0);
  });
});

describe("counts", () => {
  it("adds up blocks and averages time", () => {
    const track = { tp: [1, 2, 3], fn: [0, 1, 0], fp: [5, 0, 0], us: [10, 20, 60] };
    expect(totals(track, 0, 2)).toEqual({ caught: 3, missed: 1, falseAlarms: 5, attacks: 4, us: 15 });
    expect(totals(track, 2, 99)).toEqual({ caught: 3, missed: 0, falseAlarms: 0, attacks: 3, us: 60 });
    expect(totals(track, 0, 0).us).toBeNull();
  });

  it("smooths over the last blocks only", () => {
    expect(smooth([10, 20, 30, 40], 2)).toEqual([10, 15, 25, 35]);
  });

  it("leaves the learning rows out of a live run", () => {
    const block = (start: number, tp: number) => ({ start, tp, fn: 1, fp: 0, service_mean_ns: 2000 }) as never;
    const live = tracksFromBlocks({ static: [block(0, 9), block(100, 7)], incremental: [block(100, 8)], effort: [] }, 100);
    expect(live.static.tp).toEqual([7]);
    expect(live.incremental.us).toEqual([2]);
    expect(blocksReady(live)).toBe(0); // one detector has nothing yet
  });
});

describe("words follow the numbers", () => {
  it("never rounds a miss up to 100%", () => {
    expect(percent(0.99999)).toBe("99.9%");
    expect(percent(1)).toBe("100%");
    expect(percent(0.55)).toBe("55%");
    expect(percent(null)).toBe("—");
  });

  it("says less, more or about the same time", () => {
    expect(timeWords(110, 189)).toBe("42% less computing time than");
    expect(timeWords(120, 100)).toBe("20% more computing time than");
    expect(timeWords(99, 100)).toBe("about the same computing time as");
  });

  it("tells the stretches apart", () => {
    expect(stretchAt(parts, 1).key).toBe("known");
    expect(stretchAt(parts, at("new")).key).toBe("quiet"); // the last block before it
    expect(stretchAt(parts, at("new") + 1).key).toBe("new");
    expect(stretchAt(parts, blocks + 5).key).toBe("new");
    expect(story(demo, demo.tracks, 5).title).toBe("An attack they all know");
    expect(story(demo, demo.tracks, at("quiet", 40)).title).toBe("Normal traffic");
    expect(story(demo, demo.tracks, at("new", 2)).text).toContain("None of the three has seen one");
    expect(story(demo, demo.tracks, at("new", 2)).title).toContain("Concept drift");
    expect(story(demo, demo.tracks, at("new", 60)).text).toMatch(/has missed [\d,]+ of [\d,]+ attack connections/);
  });

  it("does not claim that ours eases off when it does not", () => {
    const slow: Tracks = { ...demo.tracks, effort: { ...demo.tracks.effort, us: demo.tracks.incremental.us } };
    expect(story(demo, slow, at("quiet", 40)).text).not.toContain("eases off");
    expect(verdict(demo, slow).text).toContain("about the same computing time as");
  });

  it("reads the clock at a row", () => {
    expect(clockAt([[0, "15:00:10"], [500, "15:10:00"]], 499)).toBe("15:00");
    expect(clockAt(demo.clock, demo.phases.at(-1)!.from)).toBe("15:56");
  });
});
