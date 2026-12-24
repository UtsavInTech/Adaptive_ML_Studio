/** The saved reports the story pages quote, read from research_testbed/reports when the app is built.
 *  No number on Home, Results or How it works is typed in, and none needs the server to be running. */

import checks from "../../../research_testbed/reports/checks/tables/checks.csv?raw";
import deepCost from "../../../research_testbed/reports/deep/tables/cost.csv?raw";
import deep from "../../../research_testbed/reports/deep/tables/heldout.csv?raw";
import effort from "../../../research_testbed/reports/effort/tables/settings.csv?raw";
import heldout from "../../../research_testbed/reports/heldout/tables/settings.csv?raw";
import heldoutText from "../../../research_testbed/reports/heldout/report.md?raw";
import lab from "../../../research_testbed/reports/live/tables/lab_heldout.csv?raw";
import labAfter from "../../../research_testbed/reports/live/tables/lab_after.csv?raw";
import live from "../../../research_testbed/reports/live/tables/live.csv?raw";
import onceTypes from "../../../research_testbed/reports/learn_once/tables/attack_types.csv?raw";
import once from "../../../research_testbed/reports/learn_once/tables/settings.csv?raw";
import second from "../../../research_testbed/reports/second_computer/tables/settings.csv?raw";
import week from "../../../research_testbed/reports/phase2/tables/settings.csv?raw";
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
  checks: parseCsv(checks),
  live: parseCsv(live),
  lab: parseCsv(lab),
  labAfter: parseCsv(labAfter),
  deep: parseCsv(deep),
  deepCost: parseCsv(deepCost),
};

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

export type Bigger = { caught: number; mistakes: number };

/** A larger model's mean over its runs on one day of the recorded week. */
export function bigger(model: string, day: string): Bigger | null {
  const rows = REPORTS.deep.filter((r) => r.model === model && r.day === day);
  const mean = (key: string) => rows.reduce((sum, r) => sum + (num(r[key]) ?? 0), 0) / rows.length;
  return rows.length ? { caught: mean("caught_share"), mistakes: mean("mistakes") } : null;
}

/** Its time per connection on one core of our laptop's processor, µs. */
export function biggerCost(model: string): number | null {
  const rows = REPORTS.deepCost.filter((r) => r.model === model).map((r) => num(r.total_us) ?? 0);
  return rows.length ? rows.reduce((a, b) => a + b, 0) / rows.length : null;
}

/** Share of a day's attack connections the detector that learned once flagged: all of them, or one kind. */
export function onceCaught(day: string, attack?: string): number | null {
  const rows = REPORTS.onceTypes.filter((r) => r.setting === day && r.attack === "1" && (!attack || r.label === attack));
  const sum = (key: string) => rows.reduce((total, r) => total + (num(r[key]) ?? 0), 0);
  return rows.length ? sum("flagged") / sum("connections") : null;
}

export type Levels = { low: number; medium: number; full: number };

/** How many connections of a day ours handled at each effort level, from the held-out report. */
export function levels(day: string, tier = "small_sim", text = heldoutText): Levels | null {
  const line = text.split("\n").find((l) => l.startsWith(`| ${day} | ${tier} | `) && l.includes("cheap "));
  const found = line && /cheap ([\d,]+) · medium ([\d,]+) · rich ([\d,]+)/.exec(line);
  if (!found) return null;
  const [low, medium, full] = found.slice(1).map((n) => num(n.replace(/,/g, "")) ?? 0);
  return { low, medium, full };
}
