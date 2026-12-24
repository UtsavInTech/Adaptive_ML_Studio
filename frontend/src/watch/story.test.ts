import { describe as suite, expect, test } from "vitest";

import { answeredWrongly, describe, headline, percent, running, waiting, type Facts, type Question, type WatchEvent, type WatchState } from "./story";

const scan: Facts = { connections: 15, senders: ["127.0.0.66"], sender_count: 1, ports: 15, port: 80, seconds: 0.4, sender_connections: 15, refused: 1, sent: 0, received: 0, ms: 0 };
const guess: Facts = { ...scan, ports: 1, seconds: 1.3, refused: 0, sent: 159, received: 1799, ms: 47 };
const backup: Facts = { ...scan, senders: ["127.0.0.40"], ports: 1, seconds: 5.6, refused: 0, sent: 612_000, received: 6 };

const question = (over: Partial<Question> = {}): Question => ({ id: 0, asked: 61, answered: null, attack: null, seen: 15, own: [0, 0], again: 0, facts: scan, ...over });
const event = (over: Partial<WatchEvent> = {}): WatchEvent => ({ id: 0, kind: "scan", name: "Port scan", attack: true, from: 60, to: null, sender: "127.0.0.66", asked_after: null, question: null, seen: 0, ours: {}, once: {}, ...over });
const state = (over: Partial<WatchState> = {}): WatchState => ({ phase: "watching", message: null, questions: [], events: [], ...over });

suite("what a question says", () => {
  test("a port scan", () => {
    expect(describe(scan, 4)).toEqual([
      "One computer, 127.0.0.66, opened 15 connections in less than a second.",
      "They went to 15 different ports. Every one was refused.",
      "An ordinary visitor opens about 4 in ten seconds.",
    ]);
  });
  test("password guessing", () => {
    expect(describe(guess, 4)[1]).toBe("They all went to the website. Each sent 159 bytes and got 1,799 bytes back.");
    expect(describe(guess, 4)[0]).toContain("in 1 second.");
  });
  test("a backup names its size, and several senders are counted", () => {
    expect(describe(backup)[1]).toBe("They all went to the website. Each sent 612 KB and got 6 bytes back.");
    expect(describe({ ...backup, sender_count: 7 })[0]).toBe("7 computers opened 15 connections in 6 seconds.");
  });
  test("a second question says why it is asked", () => {
    const more = { ...scan, connections: 300, seconds: 7.4 };
    expect(describe(more, 4, 1)[0]).toBe("You said this was normal. Since then it came 300 times in 7 seconds.");
    const asked = question({ again: 1, facts: more });
    expect(headline(state({ events: [event({ question: 0 })], questions: [asked] })).title).toBe("Are you sure? It asks again");
  });
  test("no comparison when the sender is no busier than usual", () => {
    expect(describe({ ...backup, sender_connections: 5 }, 4)).toHaveLength(2);
  });
});

suite("the headline follows the run", () => {
  const title = (s: Partial<WatchState>) => headline(state(s)).title;
  test("before it watches", () => {
    expect(title({ phase: "idle" })).toContain("live on this laptop");
    expect(title({ phase: "permission" })).toContain("permission");
    expect(headline(state({ phase: "learning", learning: { done: 120, of: 300 } })).text).toContain("120 seen so far");
    expect(headline(state({ phase: "failed", message: "The answer was No." })).text).toBe("The answer was No.");
  });
  test("a first attack: noticed, answered, over", () => {
    expect(title({})).toContain("normal looks like");
    expect(title({ events: [event()] })).toBe("Port scan: the attack has started");
    expect(title({ events: [event({ question: 0 })], questions: [question()] })).toContain("asks you");
    const yes = question({ attack: true, answered: 66 });
    expect(headline(state({ events: [event({ question: 0, seen: 300, ours: { attack: 120 } })], questions: [yes] })).text).toContain("caught 120 connections");
    const over = headline(state({ events: [event({ question: 0, to: 85, seen: 1000, ours: { attack: 740 }, once: { attack: 1000 } })], questions: [yes] }));
    expect(over.title).toBe("Port scan over: one answer from you taught it");
    expect(over.text).toContain("Ours caught 74% of the 1,000 connections");
    expect(over.text).toContain("learned once caught 100%");
  });
  test("the second time needs no question", () => {
    const events = [event({ question: 0, to: 85, seen: 1000, ours: { attack: 740 } }), event({ id: 1, from: 100, to: 125, sender: "127.0.0.67", seen: 1000, ours: { attack: 996 }, once: { attack: 0 } })];
    const now = headline(state({ events, questions: [question({ attack: true })] }));
    expect(now.title).toBe("This time it needed no help");
    expect(now.text).toContain("over 99%");
    expect(now.text).toContain("another computer, 127.0.0.67");
  });
  test("an attack it recognises from another one is not called a second time", () => {
    const now = headline(state({ events: [event({ kind: "flood", name: "Request flood", to: 85, seen: 1500, ours: { attack: 1400 } })] }));
    expect(now.title).toBe("It caught the request flood without asking");
    expect(now.text).not.toContain("another computer");
  });
  test("a wrong answer is pointed out, for as long as it is the last event", () => {
    const no = question({ attack: false, answered: 66 });
    const s = state({ events: [event({ question: 0, to: 85 })], questions: [no] });
    expect(answeredWrongly(s, no)).toBe(true);
    expect(headline(s).title).toBe("That was a practice attack");
    const alarm = question({ attack: true, facts: backup });
    expect(headline(state({ events: [event({ kind: "backup", attack: false, question: 0 })], questions: [alarm] })).title).toBe("That was the harmless backup");
  });
  test("the harmless backup", () => {
    const calm = event({ kind: "backup", name: "Night backup", attack: false, question: 0, to: 85, seen: 60, ours: { normal: 40, asking: 20 } });
    expect(headline(state({ events: [calm], questions: [question({ attack: false })] })).title).toContain("without a false alarm");
    expect(headline(state({ events: [{ ...calm, question: null }] })).title).toContain("did not ask");
  });
});

test("a percentage never hides the last few", () => {
  expect([percent(996, 1000), percent(1000, 1000), percent(3, 1000), percent(0, 10), percent(0, 0)]).toEqual(["over 99%", "100%", "under 1%", "0%", "—"]);
});

test("what is open now", () => {
  const s = state({ events: [event({ to: 5 }), event({ id: 1 })], questions: [question({ attack: true }), question({ id: 1 })] });
  expect([running(s)?.id, waiting(s)?.id]).toEqual([1, 1]);
});
