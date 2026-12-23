# Human confirmations on late labels

## Frozen before the held-out run (23 December 2026, 13:51)

- **Setting.** Incremental learning (seed 11), all rows of the day, warm-up 1,000. Ordinary labels arrive
  1 hour late by the dataset's timestamps. One person, 30 s per answer, one at a time, at most 60
  questions an hour, no new question while 3 wait.
- **Method under test.** `groups` with the defaults of `ReviewConfig`: radius 0.5, group size 20,
  100 recent rows. Chosen on Tuesday and Wednesday.
- **Comparisons**, same person, budget and answer memory: `random`, `unlike` (5 seeds each), `alerts`.
- **Pass rule.** On each of Thursday and Friday, `groups` makes fewer errors than the mean of
  `random` and the mean of `unlike`.
- **Secondary.** The same with 120 s per answer.
- Thursday and Friday were seen before with immediate labels, for another controller. They have not been
  run with late labels or with confirmations.

## Held-out results

Errors after warm-up. `random` and `unlike` are means of 5 seeds, with the range in brackets.

| Method | Thursday errors | Friday errors | Questions Thu / Fri |
|---|---|---|---|
| No checks | 62,721 | 254,958 | 0 / 0 |
| `alerts` | 57,851 | 254,958 | 19 / 0 |
| `random` | 42,996 (35,665 to 45,230) | 94,123 (42,571 to 140,231) | about 480 / 478 |
| `unlike` | 19,083 (13,572 to 25,120) | 141,279 (71,566 to 176,394) | about 466 / 460 |
| **`groups`** | **7,563** | **63,733** | **40 / 58** |

- **Pass rule met on both days.** Difference in errors, 10,000-row block bootstrap, 95% interval:
  against `random` −35,431 [−63,001, −12,190] Thursday and −30,393 [−53,195, −9,472] Friday; against
  `unlike` −11,520 [−18,569, −5,438] and −77,548 [−108,625, −50,702]. The bootstrap drops the last
  incomplete block, so differences are slightly smaller than in the table.
- `groups` is not always best: one of five `random` runs on Friday made fewer errors (42,571).
- **120 s per answer** (one seed for the random rules), `groups` / `unlike` / `random`: Thursday
  8,907 / 28,280 / 59,388; Friday 116,544 / 236,261 / 199,267.
- `groups` recall by attack: Infiltration-Portscan 92.1%, DDoS 92.7%, Portscan 65.1%, Botnet 47.3%.
  **Web attacks (104 rows) and Infiltration (36 rows): 0%**, as without checks.
- False alarms rise: 558 to 1,783 of 289,169 benign rows on Thursday, 12 to 783 of 291,611 on Friday.
- The engine and the offline replay gave identical predictions on every row of both days.

## Wrong answers (run after the held-out results, not part of the pass rule)

Each answer wrong with probability 10%, 3 seeds, `groups` only:

| Day | No checks | Perfect answers | 10% wrong answers |
|---|---|---|---|
| Tuesday | 6,975 | 245 | 3,056 / 7,099 / 14,296 |
| Wednesday | 171,144 | 20,048 | 22,501 / 24,852 / 53,702 |
| Thursday | 62,721 | 7,563 | 14,523 / 21,943 / 24,965 |
| Friday | 254,958 | 63,733 | 65,361 / 67,317 / 131,452 |

One wrong answer is copied to every similar row until it expires. On Tuesday two of three runs were worse
than asking nobody, and one Friday run raised false alarms on 11.3% of benign rows. A second question
about a group before trusting its answer is the obvious repair; it is not built or tested.

## Limits

- The person is simulated: the answer is the dataset's label. No real person has been tested.
- One dataset, one base model, one model seed, and one ordinary-label delay (1 hour).
- The setting changed during development. Delays were first counted in rows, with 20 questions per 10,000
  rows. 1,000 rows proved to be only about 15 to 75 s, so delays and the budget moved to real time. About 30
  rule and setting variants were tried on Tuesday and Wednesday, including group size and radius.
- `groups` had its settings tuned on those days; `random` and `unlike` were tried at fewer settings.
- The layer cost 66 to 84 µs per row, measured with other jobs running. The effort controller's modelled
  budget does not include it.
- Nearest-neighbour memory and asking about novel groups are known ideas. A search of related work is
  needed before claiming novelty.
