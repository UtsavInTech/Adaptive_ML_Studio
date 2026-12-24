import { describe, expect, it } from "vitest";

import type { Approach } from "./names";
import { REPORTS, bigger, levels, liveShare, liveVisits, networkCost, networkDay, networkLearns, onceCaught, otherTime, parseCsv, rightAnswers, stepTimes, type Rule, type Speed } from "./reports";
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

  it("still say what How it works says about drift: the same frozen model fails, works and fails again", () => {
    expect(onceCaught("thursday", "Infiltration - Portscan")!).toBeLessThan(0.01);
    expect(onceCaught("friday", "Portscan")!).toBeGreaterThan(0.99);
    expect(onceCaught("friday", "DDoS")!).toBeLessThan(0.01);
  });

  it("still say what the section on other data says: ours keeps up with fast and slow drift, but saves no time there", () => {
    for (const data of ["elec2", "occupancy"] as const) {
      const right = (approach: Approach, speed: Speed | "none") => rightAnswers(data, approach, speed)!;
      for (const speed of ["fast", "slow"] as const) {
        expect(right("effort", speed)).toBeGreaterThan(right("effort", "none") - 0.03);
        expect(right("joint", speed)).toBeGreaterThan(right("joint", "none") - 0.03);
        expect(right("incremental", speed)).toBeLessThan(right("incremental", "none") - 0.04);
        expect(right("static", speed)).toBeLessThan(right("static", "none") - 0.1);
        expect(right("effort", speed)).toBeGreaterThan(right("incremental", speed));
      }
      expect(otherTime(data, "effort")!).toBeGreaterThan(0.95 * otherTime(data, "incremental")!);
    }
    expect(rightAnswers("occupancy", "effort", "none")!).toBeLessThan(rightAnswers("occupancy", "incremental", "none")!); // and says so
  });

  it("still say where the time goes: into preparing and learning, hardly into checking for drift", () => {
    const everything = stepTimes("incremental")!, rules = stepTimes("joint")!, ours = stepTimes("effort")!;
    expect((everything.prepare + everything.learn) / everything.total).toBeGreaterThan(0.9);
    expect(rules.drift / rules.total).toBeLessThan(0.02);
    expect(ours.prepare + ours.learn).toBeLessThan(0.6 * (rules.prepare + rules.learn)); // where ours saves
    expect(everything.total).toBeCloseTo(everything.prepare + everything.guess + everything.learn + everything.check, 6);
    expect(stepTimes("static")).toBeNull();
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

  it("still say what the live section says: ours knows an attack the second time, the frozen network never does", () => {
    for (const attack of ["Password guessing", "Request flood"]) {
      expect(liveShare("learn once", attack, 1)!).toBeLessThan(0.05);
      expect(liveShare("ours", attack, 2)!).toBeGreaterThan(0.9);
      expect(liveShare("no crowd", attack, 2)!).toBeLessThan(0.05);
    }
    expect(liveShare("ours", "Port scan", 2)!).toBeGreaterThan(0.99);
    const ours = liveVisits("ours")!, once = liveVisits("learn once")!;
    expect(ours.wrong / ours.visits).toBeLessThan(0.001);
    expect(once.wrong).toBeGreaterThan(20 * ours.wrong);
  });

  it("still say what the section on bigger models says", () => {
    for (const model of ["forest", "network"]) {
      expect(bigger(model, "thursday")!.caught).toBeLessThan(0.01);
      expect(bigger(model, "friday")!.caught).toBeGreaterThan(0.9);
    }
    expect(bigger("nothing like it", "friday")).toBeNull();
  });

  it("still say that our idea works in the network: as few mistakes from a third of the traffic, in a third less time or better", () => {
    const aDay = (rule: Rule) => (networkDay(rule, "thursday")!.mistakes + networkDay(rule, "friday")!.mistakes) / 2;
    const tree = comparison(REPORTS.heldout, [], "small_sim")!.sides.effort.mistakes;
    expect(aDay("our rule")).toBeLessThan(1.05 * aDay("always"));
    expect(aDay("our rule")).toBeLessThan(tree / 2);
    expect(networkLearns("our rule", ["thursday", "friday"])!).toBeLessThan(0.4);
    expect(networkCost("our rule")!).toBeLessThan((2 / 3) * networkCost("always")!);
    expect(networkDay("always", "thursday")!.caught).toBeGreaterThan(0.99);
  });

  it("hold both days of the live detector on the lab network", () => {
    expect(REPORTS.lab.map((r) => r.day)).toEqual(["thursday", "friday"]);
    expect(REPORTS.labNow.map((r) => r.day)).toEqual(["tuesday", "wednesday", "thursday", "friday"]);
    expect(Number(REPORTS.labNow.find((r) => r.day === "thursday")!.caught_share)).toBeGreaterThan(0.9);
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
