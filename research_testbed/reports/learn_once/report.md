# Research testbed report — learn_once

2 trials from 2 experiment runs. Scores are after warm-up. κ-temporal is accuracy beyond repeating the previous row's label (0 = no better). Intervals are 95 % block-bootstrap intervals (10,000-row blocks, 1000 resamples, counts summed over seeds).

Device tiers other than `standard` are **simulated with placeholder budgets**. Energy is not measured.

## Figures


## Methods compared over stream segments (Friedman, Nemenyi)

Not enough methods or segments in these runs.

## Errors, onsets and cost against the budget

| Setting | Method | Tier | Errors | κ-temporal [95 % CI] | Attack recall % | False alarms % | Σ flows before first flag (onsets) | Modelled µs/row | Measured µs/row | Budget µs/row | Rows over deadline % |
|---|---|---|--:|---|--:|--:|--:|--:|--:|--:|--:|
| friday | Static | standard | 101,716 | -18.921 [-28.509, -10.116] | 62.0 | 1.7 | 20,027 | — | 47.2 | — | — |
| thursday | Static | standard | 71,744 | -10.594 [-12.344, -8.453] | 0.6 | 0.1 | 4,971 | — | 81.4 | — | — |

## Reproducibility

No configuration was run more than once in these runs. Re-run one with `adaptiveml.experiments.rerun` (or run the protocol twice) to check reproducibility.

## Runs

- `thursday`: `20261223-152258-701025-experiment-learn-once-trained-on-all-days-before-th`
- `friday`: `20261223-153129-830554-experiment-learn-once-trained-on-all-days-before-fr`
