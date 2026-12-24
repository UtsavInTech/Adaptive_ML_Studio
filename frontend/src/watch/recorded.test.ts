import { describe, expect, it } from "vitest";

import data from "./recorded.json";
import { stateAt, type Recorded } from "./recorded";
import { headline, waiting } from "./story";

const file = data as unknown as Recorded;
const end = stateAt(file, file.seconds);
const sum = (values: number[]) => values.reduce((a, b) => a + b, 0);

describe("the recorded session", () => {
  it("starts with learning and ends stopped", () => {
    expect(stateAt(file, 0).phase).toBe("learning");
    expect(stateAt(file, file.learned_at + 1).phase).toBe("watching");
    expect(end.phase).toBe("stopped");
    expect(end.learning).toEqual({ done: file.learn, of: file.learn });
  });

  it("adds up: every attack connection was caught, missed or asked about", () => {
    const t = end.totals!;
    expect(t.ours_caught + t.ours_missed + t.ours_asking).toBeGreaterThanOrEqual(t.attacks);
    expect(t.once_caught + t.once_missed).toBe(t.attacks);
    for (const e of end.events!) expect(sum(Object.values(e.ours) as number[])).toBe(e.seen);
    expect(sum(file.lanes.ours_caught)).toBe(t.ours_caught);
    expect(sum(file.lanes.once_missed)).toBe(t.once_missed);
  });

  it("asks when it asked, and knows the answer only once it was given", () => {
    const q = file.questions[0];
    expect(waiting(stateAt(file, q.asked - 0.5))).toBeUndefined();
    const open = stateAt(file, q.asked + 1);
    expect(waiting(open)?.id).toBe(q.id);
    expect(headline(open).title).toContain("asks you");
    expect(open.events!.at(-1)!.question).toBe(q.id);
    expect(waiting(stateAt(file, q.answered! + 0.5))).toBeUndefined();
    expect(stateAt(file, q.answered! + 0.5).questions![0].attack).toBe(q.attack);
  });

  it("shows an event only from its start, and as running until its end", () => {
    const e = file.events[1];
    expect(stateAt(file, e.from - 1).events!.some((x) => x.id === e.id)).toBe(false);
    expect(stateAt(file, e.from + 3).events!.at(-1)!.to).toBeNull();
    expect(stateAt(file, e.to! + 1).events![1].to).toBe(e.to);
  });

  it("keeps three minutes in the picture", () => {
    const { lanes } = end;
    expect(lanes!.normal.length).toBeLessThanOrEqual(180);
    expect(lanes!.from + lanes!.normal.length).toBe(file.seconds + 1);
  });

  it("carries no traffic: only counts and the practice network's own addresses", () => {
    const text = JSON.stringify(data);
    const addresses = new Set(text.match(/\d+\.\d+\.\d+\.\d+/g));
    expect([...addresses].every((a) => a.startsWith("127.0.0."))).toBe(true);
    expect(text).not.toContain("packets");
  });
});
