/** The project's main comparison, read from the saved reports. Pure functions over a report's settings
 *  table, so Home and Results always show the same numbers and every sentence follows them. */

import type { Report } from "./api";
import type { Approach } from "./names";

export type Row = Record<string, string>;

export type Side = {
  /** Mean computing time per connection, µs; null when it was not measured on the same computer. */
  us: number | null;
  /** Share of attack connections flagged, 0-1. */
  caught: number;
  /** Share of normal connections flagged, 0-1. */
  falseAlarms: number;
  /** Mean wrong decisions per day, missed attacks and false alarms together. */
  mistakes: number;
};

export type Comparison = {
  days: string[];
  /** The device's time limit per connection, µs. */
  limitUs: number;
  sides: Partial<Record<Approach, Side>> & { incremental: Side; effort: Side };
};

const DAYS = ["thursday", "friday"];

export function tableRows(report: Report | null | undefined, name = "settings.csv"): Row[] {
  const table = report?.tables.find((t) => t.path.endsWith(name));
  return table ? table.rows.map((cells) => Object.fromEntries(table.columns.map((c, i) => [c, cells[i] ?? ""]))) : [];
}

export const num = (value: string | undefined): number | null => {
  if (value == null || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
};

/** Average over the days; null unless every day is there and complete. */
function side(rows: Row[], timed = true): Side | null {
  if (rows.length !== DAYS.length) return null;
  const mean = (key: string): number | null => {
    const values = rows.map((r) => num(r[key]));
    return values.some((v) => v == null) ? null : (values as number[]).reduce((a, b) => a + b, 0) / values.length;
  };
  const caught = mean("recall"), falseAlarms = mean("false_alarm_rate"), mistakes = mean("errors"), us = timed ? mean("mean_us") : null;
  if (caught == null || falseAlarms == null || mistakes == null || (timed && us == null)) return null;
  return { us, caught, falseAlarms, mistakes };
}

/** `heldout` holds the approaches that keep learning, `once` the detector frozen after the earlier
 *  days. That one ran on another computer, so its time is left out. */
export function comparison(heldout: Row[], once: Row[], tier: string): Comparison | null {
  const pick = (rows: Row[], method: string, on?: string) =>
    DAYS.map((day) => rows.find((r) => r.setting === day && r.method === method && (!on || r.tier === on))).filter((r): r is Row => !!r);
  const incremental = side(pick(heldout, "incremental", tier));
  const effort = side(pick(heldout, "effort", tier));
  const limitUs = num(pick(heldout, "effort", tier)[0]?.budget_us);
  if (!incremental || !effort || limitUs == null || limitUs <= 0) return null;
  const joint = side(pick(heldout, "joint", tier));
  const frozen = side(pick(once, "static"), false);
  return { days: DAYS, limitUs, sides: { ...(frozen && { static: frozen }), incremental, ...(joint && { joint }), effort } };
}

/** 0.0058 → "0.6%". One decimal, and never "100%" while something was missed. */
export function percent(value: number | null | undefined, digits = 1): string {
  if (value == null) return "—";
  const text = (value * 100).toFixed(digits);
  return `${value < 1 && Number(text) === 100 ? (100 - 10 ** -digits).toFixed(digits) : text}%`;
}

export const whole = (value: number | null | undefined): string => (value == null ? "—" : Math.round(value).toLocaleString("en-US"));

/** "inside the limit", "at the limit" (within 5%), or "48% over the limit". */
export function limitWords(us: number, limitUs: number): string {
  const over = us / limitUs - 1;
  if (over <= 0) return "inside the limit";
  if (over <= 0.05) return "at the limit";
  return `${Math.round(over * 100)}% over the limit`;
}

/** "45% less", "12% more" or "about the same", from two measured times. */
export function lessTime(ours: number, other: number): string {
  const saved = Math.round((1 - ours / other) * 100);
  return Math.abs(saved) < 3 ? "about the same" : saved > 0 ? `${saved}% less` : `${-saved}% more`;
}
