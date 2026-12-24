/** The saved reports the story pages quote, read from research_testbed/reports when the app is built.
 *  No number on Home, Results or How it works is typed in, and none needs the server to be running. */

import checks from "../../../research_testbed/reports/checks/tables/checks.csv?raw";
import deep from "../../../research_testbed/reports/deep/tables/heldout.csv?raw";
import network from "../../../research_testbed/reports/deep/tables/live_network.csv?raw";
import networkTime from "../../../research_testbed/reports/deep/tables/live_network_time.csv?raw";
import effort from "../../../research_testbed/reports/effort/tables/settings.csv?raw";
import heldout from "../../../research_testbed/reports/heldout/tables/settings.csv?raw";
import heldoutText from "../../../research_testbed/reports/heldout/report.md?raw";
import lab from "../../../research_testbed/reports/live/tables/lab_heldout.csv?raw";
import labNow from "../../../research_testbed/reports/live/tables/lab_now.csv?raw";
import live from "../../../research_testbed/reports/live/tables/live.csv?raw";
import minutes from "../../../research_testbed/reports/live/tables/learning_minutes.csv?raw";
import onceTypes from "../../../research_testbed/reports/learn_once/tables/attack_types.csv?raw";
import once from "../../../research_testbed/reports/learn_once/tables/settings.csv?raw";
import second from "../../../research_testbed/reports/second_computer/tables/settings.csv?raw";
import otherScores from "../../../research_testbed/reports/slow_drift/tables/scores.csv?raw";
import otherTimes from "../../../research_testbed/reports/slow_drift/tables/time.csv?raw";
import week from "../../../research_testbed/reports/phase2/tables/settings.csv?raw";
import type { Approach } from "./names";
import { num, type Row } from "./results";

/** Our report tables hold plain numbers and names, never quotes or commas inside a cell. */
export function parseCsv(text: string): Row[] {
  const [head, ...lines] = text.trim().split(/\r?\n/).map((line) => line.split(","));
  return lines.map((cells) => Object.fromEntries(head.map((column, i) => [column, cells[i] ?? ""])));
}

export const REPORTS = {
  heldout: parseCsv(heldout),
  once: parseCsv(once),
  onceTypes: parseCsv(onceTypes),
  second: parseCsv(second),
  effort: parseCsv(effort),
  week: parseCsv(week),
  otherScores: parseCsv(otherScores),
  otherTimes: parseCsv(otherTimes),
  checks: parseCsv(checks),
  live: parseCsv(live),
  minutes: parseCsv(minutes),
  lab: parseCsv(lab),
  /** Today's detector, as on the Live page. (The same file has the version with the tree.) */
  labNow: parseCsv(labNow).filter((r) => r.model === "network"),
  deep: parseCsv(deep),
  network: parseCsv(network),
  networkTime: parseCsv(networkTime),
};

/** The pipeline's steps in the four groups that matter, and the report's columns for each. */
export const STEP_COLUMNS = { prepare: ["C_pre", "C_fs"], guess: ["C_inf"], learn: ["C_upd", "C_ret"], check: ["C_drift", "C_ctrl"] } as const;
export type Step = keyof typeof STEP_COLUMNS;
export type StepTimes = Record<Step, number> & { total: number; /** The check for drift alone, without deciding what to do. */ drift: number };

/** Computing time per connection by step, µs: 300,000 connections of Wednesday, small device. */
export function stepTimes(method: Approach): StepTimes | null {
  const row = REPORTS.effort.find((r) => r.setting === "core" && r.method === method && r.tier === "small_sim");
  if (!row) return null;
  const sum = (keys: readonly string[]) => keys.reduce((total, key) => total + (num(row[key]) ?? 0), 0);
  const [prepare, guess, learn, check] = (["prepare", "guess", "learn", "check"] as const).map((step) => sum(STEP_COLUMNS[step]));
  return { prepare, guess, learn, check, total: prepare + guess + learn + check, drift: sum(["C_drift"]) };
}

/** One line of the live report: a detector, a kind of traffic, the first or second time it came. */
export function liveShare(detector: string, traffic: string, time: 1 | 2): number | null {
  return num(REPORTS.live.find((r) => r.detector === detector && r.traffic === traffic && r.time === String(time))?.share_attack);
}

/** Ordinary visits of the live report, and how many of them a detector called an attack. */
export function liveVisits(detector: string): { visits: number; wrong: number } | null {
  const row = REPORTS.live.find((r) => r.detector === detector && r.traffic === "Ordinary visits");
  const visits = num(row?.connections), share = num(row?.share_attack);
  return visits == null || share == null ? null : { visits, wrong: Math.round(visits * share) };
}

export type Minutes = { sessions: number; learningTimes: number; mean: number; lowest: number; busiest: number };

/** The second password guessing after many different learning times, with visitors so many times as busy. */
export function learningMinutes(timesAsBusy: 1 | 2 | 3 | 4): Minutes | null {
  const rows = REPORTS.minutes.filter((r) => r.times_as_busy === String(timesAsBusy));
  const caught = rows.map((r) => num(r.guess_2) ?? 0);
  return rows.length ? {
    sessions: rows.length, learningTimes: new Set(rows.map((r) => r.learning)).size, mean: caught.reduce((a, b) => a + b, 0) / caught.length,
    lowest: Math.min(...caught), busiest: Math.max(...rows.map((r) => num(r.busiest_visitor) ?? 0)),
  } : null;
}

export type Bigger = { caught: number; mistakes: number };
const mean = (rows: Row[], key: string): number | null => (rows.length ? rows.reduce((sum, r) => sum + (num(r[key]) ?? 0), 0) / rows.length : null);
const dayOf = (rows: Row[]): Bigger | null => (rows.length ? { caught: mean(rows, "caught_share")!, mistakes: mean(rows, "mistakes")! } : null);

/** A larger model's mean over its runs on one day of the recorded week. */
export const bigger = (model: string, day: string): Bigger | null => dayOf(REPORTS.deep.filter((r) => r.model === model && r.day === day));

/** The Live page's network on a recorded day, told every answer: learning from everything, or by our rule. */
export type Rule = "always" | "our rule";
export const networkDay = (rule: Rule, day: string): Bigger | null => dayOf(REPORTS.network.filter((r) => r.rule === rule && r.day === day));
/** Its time per connection on one core of our laptop's processor, µs. */
export const networkCost = (rule: Rule): number | null => mean(REPORTS.networkTime.filter((r) => r.rule === rule), "us_per_connection");
/** The share of the traffic it learned from. */
export const networkLearns = (rule: Rule, days: string[]): number | null => mean(REPORTS.network.filter((r) => r.rule === rule && days.includes(r.day)), "blocks_learned");

/** Share of a day's attack connections the detector that learned once flagged: all of them, or one kind. */
export function onceCaught(day: string, attack?: string): number | null {
  const rows = REPORTS.onceTypes.filter((r) => r.setting === day && r.attack === "1" && (!attack || r.label === attack));
  const sum = (key: string) => rows.reduce((total, r) => total + (num(r[key]) ?? 0), 0);
  return rows.length ? sum("flagged") / sum("connections") : null;
}

/** The two small datasets that have nothing to do with networks, and drift that comes at once or over 2,000 rows. */
export type OtherData = "elec2" | "occupancy";
export type Speed = "fast" | "slow";
const SPEED: Record<Speed, string[]> = { fast: ["sudden"], slow: ["gradual", "incremental"] };

/** Share of right answers (0-1) once a drift was complete, or in the same rows without one: mean of all positions. */
export function rightAnswers(data: OtherData, approach: Approach, speed: Speed | "none"): number | null {
  const rows = REPORTS.otherScores.filter((r) => r.data === data && r.approach === approach && r.window === "after");
  return speed === "none" ? mean(rows, "without") : mean(rows.filter((r) => SPEED[speed].includes(r.drift)), "with_drift");
}

/** Computing time per row on that data, µs. */
export const otherTime = (data: OtherData, approach: Approach): number | null => mean(REPORTS.otherTimes.filter((r) => r.data === data && r.approach === approach), "us");

export type Levels = { low: number; medium: number; full: number };

/** How many connections of a day ours handled at each effort level, from the held-out report. */
export function levels(day: string, tier = "small_sim", text = heldoutText): Levels | null {
  const line = text.split("\n").find((l) => l.startsWith(`| ${day} | ${tier} | `) && l.includes("cheap "));
  const found = line && /cheap ([\d,]+) · medium ([\d,]+) · rich ([\d,]+)/.exec(line);
  if (!found) return null;
  const [low, medium, full] = found.slice(1).map((n) => num(n.replace(/,/g, "")) ?? 0);
  return { low, medium, full };
}
