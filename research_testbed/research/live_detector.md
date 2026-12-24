# The live detector: design, mistakes on the way, and how it was tested

Built on 24 December 2026. Results: [reports/live](../reports/live/report.md). Code: `backend/adaptiveml/watch/`.

## The question

In every experiment on the recorded week, the detector learns the right answer to each connection, at once or
an hour later. On a real network nobody supplies it. Can the detector still learn, from a person who answers as
few questions as possible?

## How it works

| Part | What it does |
|---|---|
| `reader.py` | Reads packets from Windows' own packet feed. The only part with administrator rights: one file, nothing but Python's standard library. Keeps time, addresses, ports, sizes and flags; drops the content and every packet that is not to or from the watched address |
| `connections.py` | Puts packets together into connections with the same 83 numbers as CIC-IDS2017 |
| `senders.py` | Three more numbers: how many connections the sender finished in the last ten seconds, to how many ports, and the share refused |
| `detector.py` | Judges, asks, learns |
| `practice.py` | The practice network: a website, twelve visitors, attackers, all on 127 addresses inside the laptop |

**What it learns from.** (1) The first 250 connections count as normal. (2) A person's answers. Nothing else: a
connection it had to decide by itself is never used for learning.

**When it asks.** When 15 connections that resemble nothing known arrive within a minute, all alike or all from
one sender. One question covers the group, and every later connection like it.

**When it asks again.** An answer is given about 15 connections. If something it was told is normal comes 300 times
within a minute, it asks once more and learns nothing from it until then (added on the last day; see point 7 below).

**How it decides.** Like something answered: that answer. Like ordinary traffic: normal. Like both, or like
nothing known: its model decides. The model is the learner and the effort controller of the main results,
unchanged, with the small device's limits.

## The 83 numbers are the dataset's

A model that learned from the dataset can judge a live connection only if every number is calculated in the same
way. The original packets were not available, so the formulas were checked against 17,820 published rows: some 30
relations between the numbers (rates, means, spreads, gaps, subflows, flag sums, idle time, the cut at 120 seconds).
Most hold without exception, all in more than 99.7% of rows. What the rows cannot confirm, above all the six "Bulk"
numbers and the window sizes, follows the tool's source code. As a check on the whole, a made-up pair of scan packets
gives the dataset's own row, and the network trained on the dataset recognises 100% of such scans.

One deliberate difference: a silent connection is closed after 10 seconds, not 120, so that a scan of silent ports
is not reported two minutes late.

## What went wrong on the way

1. **One wrong password looks like one login.** On the first recording, a password guess was 0.04 away from the
   nearest ordinary visit, where 0.5 counts as different. No detector that looks at one connection at a time can see
   it. The sender's three numbers fixed this. Without them ours catches none of it.
2. **It forgot what normal looks like.** After learning 870 scan connections in a row, the model called 37% of
   ordinary visits attacks. It now practises kept ordinary connections in between, one for one. That is known as
   replay in continual learning; it is not our invention.
3. **It asked twice about one attack**, because an attack changes while it builds up. A second group from the same
   sender now joins the question that is still open.
4. **It flagged busy visitors.** A visitor with 7 to 10 connections in ten seconds lies between "ordinary" and
   "guessing", and the nearest neighbour picked the wrong one. The model now decides such cases.
5. **The comparison was unfair at first.** Inside one computer Windows sends packets up to 45 times larger than a
   cable carries. The frozen network, which had never seen such packets, called 16% of ordinary visits attacks. The
   practice network now sends cable-sized packets, and its false alarms fell to about 1%.
6. **72 false alarms that were none.** The test suite ran during a live session and attacked from another address.
   The detector caught all 72 connections; the score knew only the first attacker and counted them against it. Since
   then every practice attack comes from a new address, and the tests use their own.

7. **One answer let a whole port scan through.** This one was found by the test on the other network, not before it.
   On the recorded Thursday one computer opened 15 connections to 11 ports, two thirds of them refused. The dataset
   calls them normal, so the simulated person said "normal". The real port scan came later, looked the same, and
   28,906 of its connections were let through: 53.7% caught that day. The detector now asks again when something it was
   told is normal explodes. The rule changes nothing in the live rounds, and there one wrong answer now heals by itself.
   Thursday gave the idea, so its result with the rule is not a fair test.

Steps 1 to 4 were made on the first recording (`practice-1`) and one more (`session-20261224-220217`). The report
uses a third recording, made after the design was finished.

## How it was tested

- **Practice network.** One recording of 14 minutes, a million packets, three rounds with the attacks in different
  orders. Every round is judged by a new detector that starts from the 250 connections before it.
- **Another network.** The recorded lab network of CIC-IDS2017, whole days, with the same code. The detector gets
  no right answers, only those of a simulated person who needs 30 seconds each. The learning time and the group size
  were chosen on Tuesday and Wednesday; Thursday and Friday were then run once. (Earlier work had already used those
  two days to test other detectors. This one had never seen them.) After point 7 all four days were run again; the
  report keeps both tables apart.

## What the parts are, and what is ours

Nearest-neighbour memory, replay, sender counts and asking a person (active learning) are known ideas. What we put
together is a detector that starts on a network it has never seen, asks one question per new thing, learns from the
answer within a second, and spends little computing time while nothing changes.

## Limits

- One laptop and one practice network, with programs as visitors and attacks we wrote ourselves.
- The person is simulated in all measurements, and always right unless stated.
- **Slow attacks.** An attacker with no more connections than a busy visitor looks like one.
- **The learning time is trusted.** An attack during it would be learned as normal.
- **Rights.** The reader runs from the project folder. Whoever can change that file can change what runs as
  administrator the next time a person clicks Yes.
- It has watched only the inside of the laptop, not Wi-Fi or a cable. The reader works on Windows only.
