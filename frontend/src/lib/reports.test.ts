import { describe, expect, it } from "vitest";

import { REPORTS, levels, onceCaught, parseCsv } from "./reports";
import { comparison } from "./results";

describe("the saved reports", () => {
  it("hold everything the main comparison needs, for both device sizes", () => {
    for (const tier of ["small_sim", "micro_sim"]) {
      const c = comparison(REPORTS.heldout, REPORTS.once, tier)!;
      expect(Object.keys(c.sides).sort()).toEqual(["effort", "incremental", "joint", "static"]);
    }
  });

  it("still say what the headline says: ours is inside the small device's limit, the paper's rules are not", () => {
    const { sides, limitUs } = comparison(REPORTS.heldout, REPORTS.once, "small_sim")!;
    expect(sides.effort.us!).toBeLessThan(limitUs);
    expect(sides.joint!.us!).toBeGreaterThan(limitUs);
    expect(sides.incremental.us!).toBeGreaterThan(limitUs);
    expect(Math.abs(sides.effort.caught - sides.joint!.caught)).toBeLessThan(0.005);
  });

  it("still say that a second computer agrees: about the same saving, and the same mistakes by ours", () => {
    const first = comparison(REPORTS.heldout, [], "small_sim")!.sides, second = comparison(REPORTS.second, [], "small_sim")!.sides;
    const saving = (s: typeof first) => 1 - s.effort.us! / s.joint!.us!;
    expect(Math.abs(saving(first) - saving(second))).toBeLessThan(0.05);
    expect(second.effort.mistakes).toBeCloseTo(first.effort.mistakes, 0);
  });

  it("still say that the detector which learned once knows old attacks and misses new ones", () => {
    expect(onceCaught("friday", "Portscan")!).toBeGreaterThan(0.95);
    expect(onceCaught("friday", "DDoS")!).toBeLessThan(0.01);
    expect(onceCaught("thursday")!).toBeLessThan(0.01);
    expect(onceCaught("friday", "nothing like it")).toBeNull();
  });

  it("give the effort levels of both days", () => {
    for (const day of ["thursday", "friday"]) {
      const l = levels(day)!;
      expect(l.low).toBeGreaterThan(l.full);
      expect(l.low + l.medium + l.full).toBeGreaterThan(300_000);
    }
    expect(levels("monday")).toBeNull();
  });

  it("read a table by its header", () => {
    expect(parseCsv("a,b\r\n1,2\n3\n")).toEqual([{ a: "1", b: "2" }, { a: "3", b: "" }]);
  });
});
