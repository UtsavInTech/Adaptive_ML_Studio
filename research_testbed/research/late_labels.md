# Late labels: repairs E1 and E2 (23 December 2026)

**Status: exploratory. The target was missed.** One dataset, one seed (11), label delay 1,000 rows,
simulated `small_sim` tier (placeholder budget, 100 µs per row), first 300,000 rows of each day.
Thursday and Friday have **not** been run with late labels and stay held out.

## What was added

Both are off by default, and change nothing when labels arrive at once (tested).

- **E1, `effort.arrival_grading`.** When a late label arrives, the *current* model is graded on that
  row before learning it. Before, the drift detector graded the prediction made 1,000 rows earlier,
  possibly by a model already replaced. E1 also computes inputs the late row was not prepared for;
  previously the models learned zeros in their place.
- **E2, `effort.horizon_race`.** A replacement must beat the current model over as many labels as fall
  within the delay (here 1,000), not over 20.

## Order of decisions

1. Developed on Tuesday. E1 alone was named the primary version, as the fewest errors within the
   modelled budget.
2. Target, set beforehand: fewer than incremental's 9.6k errors on Wednesday. **Missed.**
3. The "keep" variants were then run on Wednesday as a diagnosis. From that point Wednesday is a
   development slice for late labels.

## Results

Errors after warm-up. Budget is judged on modelled µs per row. Measured times are left out: the runs
shared the machine.

| Version | Tuesday errors | Modelled µs | Wednesday errors | Modelled µs |
|---|--:|--:|--:|--:|
| Incremental (no controller, no budget) | **1,147** | — | **9,566** | — |
| Effort, as before | about 3,800 | — | about 56,700 | — |
| **E1 (primary)** | 1,927 | 77 | 22,046 | 86 |
| E1 + E2 | 2,155 | 79 | 17,216 | 94 |
| E1, no feature cut | 1,436 | 111 | 23,519 | 120 |
| E1, never replace the model on drift ("keep") | 3,089 | 102 | 15,074 | 93 |
| Keep, and learn from every label | 2,948 | 100 | 9,634 | 107 |
| Keep, every label, no feature cut | 1,570 | 147 | 15,243 | 147 |

"About" values come from the runs' rounded accuracy.

Paired on Wednesday (10,000-row blocks, 29 complete blocks, 95 % interval):

- E1 − effort as before: −34,772 [−49,003, −21,852].
- E1 − incremental: +12,478 [+5,346, +21,286].
- Keep, every label − incremental: −618 [−3,225, +1,799], a tie.

## Reading

- Grading stale predictions was a large part of the failure. E1 removes about 60 % of the errors on
  Wednesday and about half on Tuesday.
- No version beats plain incremental learning on both days. "Keep, every label" ties on Wednesday,
  slightly over budget, but has 2.6 times its errors on Tuesday.
- The first explanation, that replacements forget earlier attacks, did not hold on Tuesday (keeping the
  model was worse) but fits Wednesday. It is not established.
- Results move a lot between neighbouring settings, so more tuning on these two days risks overfitting.

## Reproduce

Presets: `research_testbed/presets/late_*.yaml`. On Windows set `PYTHONUTF8=1` and `PYTHONHASHSEED=0`.
The unmodified code reproduced the saved Wednesday results on this machine first (accuracy 0.8103 and
0.9680 for effort and incremental).
