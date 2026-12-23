# Research testbed report — second_computer

6 trials from 2 experiment runs. Scores are after warm-up. κ-temporal is accuracy beyond repeating the previous row's label (0 = no better). Intervals are 95 % block-bootstrap intervals (10,000-row blocks, 1000 resamples, counts summed over seeds).

Device tiers other than `standard` are **simulated with placeholder budgets**. Energy is not measured.

## Figures


## Methods compared over stream segments (Friedman, Nemenyi)

Not enough methods or segments in these runs.

## Errors, onsets and cost against the budget

| Setting | Method | Tier | Errors | κ-temporal [95 % CI] | Attack recall % | False alarms % | Σ flows before first flag (onsets) | Modelled µs/row | Measured µs/row | Budget µs/row | Rows over deadline % |
|---|---|---|--:|---|--:|--:|--:|--:|--:|--:|--:|
| friday | Incremental | small_sim | 3,426 | 0.330 [-0.219, 0.662] | 98.8 | 0.1 | 2,300 | — | 157.3 | — | 0.6 |
| friday | Joint controller | small_sim | 1,958 | 0.616 [0.480, 0.721] | 99.6 | 0.4 | 165 | — | 152.2 | 100 | 0.6 |
| friday | Budgeted effort controller | small_sim | 1,632 | 0.680 [0.561, 0.775] | 99.7 | 0.3 | 43 | 89.9 | 91.4 | 100 | 0.3 |
| thursday | Incremental | small_sim | 4,114 | 0.337 [-0.382, 0.700] | 95.0 | 0.2 | 2,244 | — | 161.1 | — | 0.6 |
| thursday | Joint controller | small_sim | 2,327 | 0.624 [0.563, 0.675] | 97.6 | 0.2 | 53 | — | 156.8 | 100 | 0.7 |
| thursday | Budgeted effort controller | small_sim | 2,377 | 0.616 [0.556, 0.664] | 97.5 | 0.2 | 99 | 83.7 | 81.7 | 100 | 0.3 |

## Budgeted effort controller

| Setting | Tier | Seed | Rows per level | Mean modelled / measured µs vs budget | Final · peak price | Updates skipped % | Statistics rows % | Ranking rows % | Final features | Fast switches · damped · muted · warm starts | Actions |
|---|---|--:|---|---|---|--:|--:|--:|--:|---|---|
| friday | small_sim | 11 | cheap 330,992 · medium 106,028 · rich 109,537 | 89.9 / 91.4 vs 100 | 0.00 · 5.00 | 63.9 | 33.0 | 7.0 | 56 | 8 · 3 · 0 · 0 | R1_DRIFT ×21, R2_DRIFT ×19 |
| thursday | small_sim | 11 | cheap 256,755 · medium 67,062 · rich 37,259 | 83.7 / 81.7 vs 100 | 0.00 · 5.00 | 69.7 | 23.9 | 6.5 | 56 | 7 · 5 · 0 · 0 | PRICE_HALVE_FEATURES_56_TO_28 ×1, R1_DRIFT ×10, R2_DRIFT ×47, RELAX_FEATURES_28_TO_56 ×1 |

## Controller decisions

| Setting | Method | Tier | Seed | Rows in lightweight mode | Final features · stride · narrow | Peak model KB | Memory checks over budget | Actions |
|---|---|---|--:|--:|---|--:|--:|---|
| friday | Joint controller | small_sim | 11 | 546,556 | 56 · 1 · no | 1020 | 0 of 547 | R2_DRIFT ×41 |
| friday | Budgeted effort controller | small_sim | 11 | 156,377 | 56 · 1 · yes | 1191 | 0 of 547 | R1_DRIFT ×21, R2_DRIFT ×19 |
| thursday | Joint controller | small_sim | 11 | 361,075 | 56 · 1 · no | 1022 | 0 of 362 | R2_DRIFT ×60 |
| thursday | Budgeted effort controller | small_sim | 11 | 91,746 | 56 · 1 · yes | 1362 | 0 of 362 | PRICE_HALVE_FEATURES_56_TO_28 ×1, R1_DRIFT ×10, R2_DRIFT ×47, RELAX_FEATURES_28_TO_56 ×1 |

## Reproducibility

No configuration was run more than once in these runs. Re-run one with `adaptiveml.experiments.rerun` (or run the protocol twice) to check reproducibility.

## Runs

- `thursday`: `20261223-160513-674444-experiment-second-computer-thursday`
- `friday`: `20261223-160819-217426-experiment-second-computer-friday`
