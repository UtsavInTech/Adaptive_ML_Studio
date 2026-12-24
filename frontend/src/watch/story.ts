/** The Live page's logic: what the state means, in sentences a visitor can read aloud. Pure functions
 *  over the server's state, so every sentence follows the numbers. */

export type Phase = "idle" | "permission" | "learning" | "watching" | "stopped" | "failed";
export type Says = "normal" | "attack" | "asking";

export type Facts = {
  connections: number;
  senders: string[];
  sender_count: number;
  ports: number;
  port: number;
  seconds: number;
  sender_connections: number;
  refused: number;
  sent: number;
  received: number;
  ms: number;
};

export type Question = {
  id: number;
  asked: number;
  answered: number | null;
  attack: boolean | null;
  seen: number;
  /** How often the model alone gave the person's answer: [right, of the last n]. */
  own: [number, number];
  /** How often it was asked about again, because what was called normal suddenly came much more often. */
  again: number;
  facts: Facts;
};

export type WatchEvent = {
  id: number;
  kind: string;
  name: string;
  attack: boolean;
  from: number;
  to: number | null;
  /** The computer it came from. A new one for every attack. */
  sender: string | null;
  asked_after: number | null;
  question: number | null;
  seen: number;
  ours: Partial<Record<Says, number>>;
  once: Partial<Record<Says, number>>;
};

export type LaneKey = "learning" | "normal" | "attacks" | "ours_caught" | "ours_missed" | "ours_false" | "ours_asking" | "once_caught" | "once_missed" | "once_false"
  | "effort_low" | "effort_medium" | "effort_full";
export type Lanes = { from: number } & Record<LaneKey, number[]>;

export type FeedRow = {
  t: number;
  from: string;
  you: boolean;
  port: number;
  sent: number;
  received: number;
  ms: number;
  attack: boolean;
  ours: Says | null;
  once: Says;
};

export type Offer = { kind: string; name: string; attack: boolean };

export type WatchState = {
  phase: Phase;
  message: string | null;
  active?: boolean;
  cannot_run?: string | null;
  site?: string;
  events_offered?: Offer[];
  learning?: { done: number; of: number };
  packets?: number;
  now?: number;
  learned_at?: number | null;
  usual?: number | null;
  questions?: Question[];
  events?: WatchEvent[];
  feed?: FeedRow[];
  lanes?: Lanes;
  totals?: Record<Exclude<LaneKey, "learning">, number>;
  speed?: { ours: number | null; once: number | null; level: string | null };
  once_facts?: { connections: number; seconds: number; card: string };
};

export const count = (value: number): string => value.toLocaleString("en-US");

/** A share as a whole percentage that never rounds a miss away: 99.6% is "over 99%", not "100%". */
export function percent(part: number, whole: number): string {
  if (!whole) return "—";
  const share = (part / whole) * 100;
  if (share > 99 && share < 100) return "over 99%";
  if (share > 0 && share < 1) return "under 1%";
  return `${Math.round(share)}%`;
}

const plural = (n: number, one: string, many = `${one}s`) => `${count(n)} ${n === 1 ? one : many}`;
const size = (bytes: number) => (bytes >= 1_000_000 ? `${(bytes / 1_000_000).toFixed(1)} MB` : bytes >= 10_000 ? `${Math.round(bytes / 1000)} KB` : `${count(bytes)} bytes`);

/** What a person needs to know to say whether it is an attack. The first line says who did what. */
export function describe(facts: Facts, usual?: number | null, again = 0): string[] {
  const time = facts.seconds < 1 ? "less than a second" : plural(Math.round(facts.seconds), "second");
  const lines = [
    again > 0
      ? `You said this was normal. Since then it came ${count(facts.connections)} times in ${time}.`
      : facts.sender_count === 1
      ? `One computer, ${facts.senders[0]}, opened ${facts.connections} connections in ${time}.`
      : `${facts.sender_count} computers opened ${facts.connections} connections in ${time}.`,
  ];
  const every = facts.refused > 0.95 ? "Every one was refused." : facts.refused > 0.5 ? "Most were refused." : `Each sent ${size(facts.sent)} and got ${size(facts.received)} back.`;
  lines.push(facts.ports > 3 ? `They went to ${facts.ports} different ports. ${every}` : `They all went to ${facts.port === 80 ? "the website" : `port ${facts.port}`}. ${every}`);
  if (usual && facts.sender_connections > usual * 2) lines.push(`An ordinary visitor opens about ${usual} in ten seconds.`);
  return lines;
}

export const waiting = (state: WatchState): Question | undefined => state.questions?.find((q) => q.attack === null);
export const running = (state: WatchState): WatchEvent | undefined => state.events?.find((e) => e.to === null);

/** How many times this kind of event had already happened when this one started. */
export const earlier = (events: WatchEvent[], event: WatchEvent): number => events.filter((e) => e.kind === event.kind && e.id < event.id).length;

/** The event a question is about, if it is one we started. */
export const eventOf = (state: WatchState, question: Question): WatchEvent | undefined =>
  state.events?.find((e) => e.question === question.id);

/** True when the person's answer does not match what we really started. */
export const answeredWrongly = (state: WatchState, question: Question): boolean => {
  const event = eventOf(state, question);
  return !!event && question.attack !== null && question.attack !== event.attack;
};

export type Now = { title: string; text: string };

/** The headline of the moment. */
export function headline(state: WatchState): Now {
  const { phase } = state;
  if (phase === "idle") {
    return {
      title: "The same idea, live on this laptop",
      text: "A small college website runs inside this laptop, with twelve visitors. The detector reads their real network traffic. You launch a safe practice attack. For the detector that is a drift, and nobody tells it the right answer.",
    };
  }
  if (phase === "permission") return { title: "Windows is asking for your permission", text: "Click Yes in its box. If you cannot see one, look for a flashing shield in the taskbar. The detector reads only this practice network, and never the content of what is sent." };
  if (phase === "failed") return { title: "The live detector did not start", text: state.message || "Something went wrong." };
  if (phase === "learning") {
    const { done, of } = state.learning ?? { done: 0, of: 300 };
    return { title: "Learning what normal looks like here", text: `The first ${of} connections count as normal. ${done} seen so far. Nothing to do yet.` };
  }
  const events = state.events ?? [];
  const last = events[events.length - 1];
  if (phase === "stopped") {
    return last
      ? { title: "Stopped", text: "The pictures and numbers below are from the run you just watched." }
      : { title: "Stopped", text: "Nothing was launched in this run." };
  }
  const question = waiting(state);
  if (question?.again) return { title: "Are you sure? It asks again", text: "What you called normal has suddenly become much more. Until you answer, it only marks these connections and learns nothing from them." };
  if (question) return { title: "It has noticed something new, and asks you", text: "It resembles nothing the detector knows. Until you answer, it only marks these connections and learns nothing from them." };
  const wrong = [...(state.questions ?? [])].reverse().find((q) => answeredWrongly(state, q));
  if (wrong && last && eventOf(state, wrong)?.id === last.id) {
    return wrong.attack
      ? { title: "That was the harmless backup", text: "You said it was an attack, so the detector now raises false alarms about it. Change your answer, and it learns again without the mistake." }
      : { title: "That was a practice attack", text: "You said it was normal, so the detector now lets it through. Change your answer, and it learns again without the mistake. If you do nothing and it goes on, it will ask again." };
  }
  if (!last) return { title: "It knows what normal looks like here", text: "Now launch a practice attack. The detector is not told that one has started." };
  const answered = last.question !== null;
  const caught = last.ours.attack ?? 0;
  const again = earlier(events, last);
  if (last.to === null) {
    if (!last.attack) return answered ? { title: "Good to know: the backup is harmless", text: "It has learned your answer and stays quiet about the rest." } : { title: "A backup is running", text: "Unusual, but harmless. The detector is not told either." };
    if (answered) return { title: "Now it knows", text: `Since your answer it has caught ${plural(caught, "connection")} of this attack.` };
    if (caught > 0) return { title: "It recognises this attack", text: `It has caught ${plural(caught, "connection")} so far and has no question.` };
    return { title: `${last.name}: the attack has started`, text: "The detector has not been told. Watch the blue row." };
  }
  if (!last.attack) {
    return last.ours.attack
      ? { title: "The backup is over", text: `The detector wrongly flagged ${plural(last.ours.attack, "connection")} of it.` }
      : answered ? { title: "The backup is over, without a false alarm", text: "Start it again: it will not ask twice." } : { title: "The backup is over, and it did not ask", text: "It remembers that this is harmless." };
  }
  const share = percent(caught, last.seen), once = percent(last.once.attack ?? 0, last.seen);
  if (answered) return { title: `${last.name} over: one answer from you taught it`, text: `Ours caught ${share} of the ${count(last.seen)} connections, the rest passed before it knew. The detector that learned once caught ${once}. Launch the same attack again.` };
  const where = again && last.sender ? ` It came from another computer, ${last.sender}.` : "";
  return { title: again ? "This time it needed no help" : `It caught the ${last.name.toLowerCase()} without asking`, text: `Ours caught ${share} of the ${count(last.seen)} connections without a question.${where} The detector that learned once caught ${once}.` };
}
