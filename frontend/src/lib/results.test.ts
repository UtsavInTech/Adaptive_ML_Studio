import { describe, expect, it } from "vitest";

import type { Report } from "./api";
import { METHOD_LABELS } from "./names";
import { comparison, lessTime, limitWords, num, percent, tableRows, whole, type Row } from "./results";

const row = (setting: string, method: string, tier: string, us: number, errors: number, extra: Partial<Row> = {}): Row => ({
  setting, method, tier, mean_us: String(us), errors: String(errors), recall: "0.98", false_alarm_rate: "0.004", budget_us: "", ...extra,
});
const HELDOUT = [
  row("thursday", "incremental", "small_sim", 150, 4000), row("friday", "incremental", "small_sim", 152, 3500),
  row("thursday", "joint", "small_sim", 154, 2400), row("friday", "joint", "small_sim", 142, 2000),
  row("thursday", "effort", "small_sim", 74, 2400, { budget_us: "100.0" }), row("friday", "effort", "small_sim", 90, 1600, { budget_us: "100.0", recall: "0.99" }),
  row("thursday", "effort", "micro_sim", 48, 2300, { budget_us: "50.0" }),
];
const ONCE = [row("thursday", "static", "standard", 81, 71000, { recall: "0.006" }), row("friday", "static", "standard", 80, 200000, { recall: "0.4" })];

describe("the main comparison", () => {
  const c = comparison(HELDOUT, ONCE, "small_sim")!;

  it("averages the two days for each approach", () => {
    expect(c.limitUs).toBe(100);
    expect(c.sides.effort).toMatchObject({ us: 82, mistakes: 2000 });
    expect(c.sides.effort.caught).toBeCloseTo(0.985);
    expect(c.sides.joint!.us).toBe(148);
    expect(c.sides.static!.caught).toBeCloseTo(0.203);
  });

  it("does not show a time measured on another computer next to the limit", () => {
    expect(c.sides.static!.us).toBeNull();
  });

  it("is null rather than partly made up when a day, a number or the limit is missing", () => {
    expect(comparison(HELDOUT, ONCE, "micro_sim")).toBeNull();
    expect(comparison([], [], "small_sim")).toBeNull();
    expect(comparison(HELDOUT.map((r) => ({ ...r, budget_us: "" })), ONCE, "small_sim")).toBeNull();
    expect(comparison(HELDOUT.map((r) => ({ ...r, recall: "" })), ONCE, "small_sim")).toBeNull();
  });

  it("still works without the frozen detector's report", () => {
    expect(comparison(HELDOUT, [], "small_sim")!.sides.static).toBeUndefined();
  });
});

describe("wording follows the numbers", () => {
  it("says where a time stands against the limit", () => {
    expect(limitWords(82, 100)).toBe("inside the limit");
    expect(limitWords(103, 100)).toBe("at the limit");
    expect(limitWords(148, 100)).toBe("48% over the limit");
  });

  it("compares times without claiming a saving that is not there", () => {
    expect(lessTime(82, 148)).toBe("45% less");
    expect(lessTime(100, 101)).toBe("about the same");
    expect(lessTime(120, 100)).toBe("20% more");
  });

  it("formats shares and counts", () => {
    expect(percent(0.98602)).toBe("98.6%");
    expect(percent(0.0058)).toBe("0.6%");
    expect(percent(0.99999)).toBe("99.9%");
    expect(percent(null)).toBe("—");
    expect(whole(71744.4)).toBe("71,744");
    expect(num("")).toBeNull();
  });
});

describe("names", () => {
  it("give every method one name, and no two the same", () => {
    const names = Object.values(METHOD_LABELS);
    expect(new Set(names).size).toBe(names.length);
  });

  it("reads a report's table by its columns", () => {
    const report = { name: "x", markdown: "", figures: [], tables: [{ path: "tables/settings.csv", columns: ["a", "b"], rows: [["1"]] }] } as Report;
    expect(tableRows(report)).toEqual([{ a: "1", b: "" }]);
    expect(tableRows(null)).toEqual([]);
  });
});
