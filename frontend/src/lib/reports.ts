/** The saved reports the story pages quote, read from research_testbed/reports when the app is built.
 *  No number on Home, Results or How it works is typed in, and none needs the server to be running. */

import checks from "../../../research_testbed/reports/checks/tables/checks.csv?raw";
import effort from "../../../research_testbed/reports/effort/tables/settings.csv?raw";
import heldout from "../../../research_testbed/reports/heldout/tables/settings.csv?raw";
import heldoutText from "../../../research_testbed/reports/heldout/report.md?raw";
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
};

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
