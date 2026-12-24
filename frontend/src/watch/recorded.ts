/** Plays a recorded live session on the Live page, for a computer that cannot read traffic itself. The
 *  file holds what the page showed, second by second (research_testbed/scripts/export_live.py); this turns
 *  any moment of it back into the state the server would have sent. */

import type { LaneKey, Lanes, Question, WatchEvent, WatchState } from "./story";

type EventHead = Omit<WatchEvent, "seen" | "ours" | "once">;
type QuestionHead = Omit<Question, "seen" | "own">;

/** One second: [second, learned so far, totals, the event's id (-1: none yet), its connections, what ours
 *  said (normal, attack, asking), what the other said (normal, attack), per question: connections, the
 *  model alone right, of the last]. Without an event, the event's numbers are left out. */
type Step = [number, number, number[], ...unknown[]];

export type Recorded = {
  recorded: { utc: string; computer: string };
  seconds: number;
  learned_at: number;
  learn: number;
  usual: number;
  once_facts: NonNullable<WatchState["once_facts"]>;
  answer_after: number;
  totals: LaneKey[];
  lanes: Record<LaneKey, number[]>;
  events: EventHead[];
  questions: QuestionHead[];
  steps: Step[];
};

const SHOWN_S = 180;

type EventCounts = Pick<WatchEvent, "seen" | "ours" | "once">;
const NOTHING: EventCounts = { seen: 0, ours: {}, once: {} };

/** The state at `t` seconds into the recording. */
export function stateAt(file: Recorded, t: number): WatchState {
  const now = Math.min(Math.max(0, t), file.seconds);
  const at = Math.min(Math.floor(now), file.steps.length - 1);
  const counts = new Map<number, EventCounts>();
  for (let s = 0; s <= at; s++) {
    const [, , , id, seen, normal, attack, asking, onceNormal, onceAttack] = file.steps[s] as unknown as number[];
    if (id >= 0) counts.set(id, { seen, ours: { normal, attack, asking }, once: { normal: onceNormal, attack: onceAttack } });
  }
  const [, done, totals, ...rest] = file.steps[at];
  const perQuestion = rest[rest.length - 1] as [number, number, number][];
  const from = Math.max(0, at - SHOWN_S + 1);
  const lanes = Object.fromEntries(Object.entries(file.lanes).map(([k, v]) => [k, v.slice(from, at + 1)])) as Record<LaneKey, number[]>;
  const past = (moment: number | null) => moment !== null && moment <= now;
  const questions: Question[] = file.questions.filter((q) => past(q.asked)).map((q) => {
    const [seen, right, of] = perQuestion[q.id] ?? [q.facts.connections, 0, 0];
    return { ...q, answered: past(q.answered) ? q.answered : null, attack: past(q.answered) ? q.attack : null, seen, own: [right, of] };
  });
  const asked = new Set(questions.map((q) => q.id));
  const events: WatchEvent[] = file.events.filter((e) => e.from <= now).map((e) => {
    const open = e.question !== null && asked.has(e.question);
    return { ...e, to: past(e.to) ? e.to : null, question: open ? e.question : null, asked_after: open ? e.asked_after : null, ...(counts.get(e.id) ?? NOTHING) };
  });
  return {
    phase: now >= file.seconds ? "stopped" : now < file.learned_at ? "learning" : "watching",
    message: null,
    now,
    learned_at: past(file.learned_at) ? file.learned_at : null,
    learning: { done, of: file.learn },
    usual: file.usual,
    once_facts: file.once_facts,
    lanes: { from, ...lanes } as Lanes,
    totals: Object.fromEntries(file.totals.map((k, i) => [k, totals[i]])) as WatchState["totals"],
    questions,
    events,
    feed: [],
  };
}
