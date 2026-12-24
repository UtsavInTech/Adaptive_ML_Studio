# Fast and slow drift on other data

The controller of the main test, unchanged, with the other approaches and the same small device's limits, on two small public
datasets. The drift was added on purpose, at five positions in each. Every approach also ran without it. The tables show how many
percentage points of right answers the drift cost in the same rows: the mean of the five positions, lowest and highest in
brackets. Below zero means it was right more often with the drift. Script, setup and what we expected:
`research_testbed/scripts/slow_drift.py`.

## Electricity

45,312 rows. The drift begins at row 10,000, 16,000, 22,000, 28,000, 34,000.

### Points lost once the drift was complete

| Approach | Sudden | Gradual | Incremental | Right answers without a drift |
|---|--:|--:|--:|--:|
| Learn once | 22.1 (0.7 to 39.6) | 12.4 (5.2 to 28.4) | 12.4 (5.2 to 28.4) | 60.3% |
| Learn from everything | 8.2 (0.9 to 14.2) | 4.9 (-0.4 to 9.5) | 3.9 (-0.9 to 10.4) | 78.5% |
| Rules from our review paper | 2.1 (-0.8 to 4.0) | 2.3 (-1.0 to 5.5) | -0.7 (-3.4 to 1.8) | 80.8% |
| **Ours** | 3.2 (-0.3 to 8.3) | 1.0 (-0.9 to 2.1) | 0.8 (-3.7 to 6.7) | 79.9% |

### Points lost while it happened

| Approach | Sudden | Gradual | Incremental | Right answers without a drift |
|---|--:|--:|--:|--:|
| Learn once | 16.2 (8.3 to 26.5) | 14.6 (1.5 to 26.1) | 14.5 (-0.9 to 29.6) | 62.4% |
| Learn from everything | 13.1 (3.8 to 24.0) | 8.2 (3.9 to 13.6) | 9.0 (2.2 to 17.8) | 78.3% |
| Rules from our review paper | 6.9 (1.8 to 10.5) | 5.1 (0.2 to 13.2) | 4.9 (-1.2 to 12.8) | 79.8% |
| **Ours** | 13.5 (6.6 to 19.8) | 6.2 (-1.1 to 12.8) | 9.6 (-1.8 to 17.5) | 82.0% |

Repeating the last right answer, without looking at the data, is right in 86.5% of these rows.

### Time per row

| Approach | Time per row | Preparing | Predicting | Learning | Checking for drift, deciding | Rows at low, medium, full effort |
|---|--:|--:|--:|--:|--:|--:|
| Learn once | 6 µs | 2 | 4 | 0 | 0 | — |
| Learn from everything | 43 µs | 3 | 9 | 31 | 0 | — |
| Rules from our review paper | 51 µs | 5 | 8 | 29 | 8 | — |
| **Ours** | 55 µs | 4 | 8 | 32 | 10 | 0% / 0% / 100% |

## Room occupancy

20,560 rows. The drift begins at row 6,000, 8,000, 10,000, 12,000, 14,000.

### Points lost once the drift was complete

| Approach | Sudden | Gradual | Incremental | Right answers without a drift |
|---|--:|--:|--:|--:|
| Learn once | 14.2 (-3.2 to 38.4) | 19.6 (-3.2 to 38.3) | 19.6 (-3.2 to 38.3) | 98.7% |
| Learn from everything | 4.6 (-1.6 to 15.1) | 6.5 (0.9 to 11.7) | 8.4 (-1.6 to 13.2) | 99.0% |
| Rules from our review paper | 0.2 (-2.8 to 4.2) | 0.9 (-5.7 to 9.6) | 0.2 (-5.5 to 5.8) | 97.1% |
| **Ours** | -1.5 (-10.3 to 1.7) | -2.1 (-10.3 to 0.4) | -1.5 (-10.3 to 4.0) | 96.1% |

### Points lost while it happened

| Approach | Sudden | Gradual | Incremental | Right answers without a drift |
|---|--:|--:|--:|--:|
| Learn once | 4.0 (-13.9 to 23.9) | 8.6 (-2.2 to 22.3) | 10.1 (-4.5 to 25.5) | 97.6% |
| Learn from everything | 4.6 (-0.5 to 14.7) | 5.4 (-1.1 to 11.3) | 4.4 (-1.2 to 9.2) | 99.1% |
| Rules from our review paper | 1.8 (-2.5 to 9.5) | 1.6 (-0.4 to 5.5) | 0.8 (-0.7 to 3.0) | 98.3% |
| **Ours** | -1.2 (-2.8 to 0.0) | -0.9 (-7.2 to 1.4) | -0.7 (-7.6 to 3.8) | 97.6% |

Repeating the last right answer, without looking at the data, is right in 99.5% of these rows.

### Time per row

| Approach | Time per row | Preparing | Predicting | Learning | Checking for drift, deciding | Rows at low, medium, full effort |
|---|--:|--:|--:|--:|--:|--:|
| Learn once | 7 µs | 2 | 5 | 0 | 0 | — |
| Learn from everything | 31 µs | 2 | 6 | 23 | 0 | — |
| Rules from our review paper | 35 µs | 4 | 6 | 21 | 5 | — |
| **Ours** | 32 µs | 3 | 6 | 13 | 10 | 55% / 0% / 45% |

## Right answers after a drift, both datasets

| Approach | Electricity, fast drift | Electricity, slow drift | Electricity, no drift | Room occupancy, fast drift | Room occupancy, slow drift | Room occupancy, no drift |
|---|--:|--:|--:|--:|--:|--:|
| Learn once | 42.2% | 45.9% | 60.3% | 84.6% | 79.1% | 98.7% |
| Learn from everything | 69.8% | 74.4% | 78.5% | 94.4% | 91.5% | 99.0% |
| Rules from our review paper | 78.7% | 79.9% | 80.8% | 98.0% | 96.1% | 97.1% |
| **Ours** | 77.9% | 78.4% | 79.9% | 98.3% | 97.7% | 96.1% |

## Reading

- **Ours recovers from slow drift as from fast drift.** Once the drift is complete it is about as often right as without one. So are
  the rules from the review paper. Learning from everything recovers only in part, and the model that learned once does not.
- **While the drift is going on** ours is no better than learning from everything on the electricity data, and the rules lose less. On
  the room data ours loses nothing in that time.
- **Without a drift, on the calm data, ours is right less often** than learning from everything. More than half of that is one false alarm: at
  row 14,900 it swapped in a fresh model that had seen only 1,248 rows, and that one was wrong 195 times between rows 16,158 and
  16,367. The drift alarm rang again, but ours ignores alarms shortly after a swap.
- **No time saved here.** On the network traffic, with 83 measurements per connection, ours needs about half the time of learning from
  everything. Here a row has 8 or 5 measurements. Checking for drift and deciding costs about as much as there is to save.
- **On electricity it works at full effort all the time.** The answer changes in 15% of the rows, and the controller takes such changes
  for a sign of drift. It would have to compare them with what is usual in the data.
- **The five positions differ a lot.** A difference of a few points between ours and the rules means nothing here.
- **Repeating the last answer** beats every approach on both datasets. That is a known property of such data, and why each approach is
  compared with itself, with and without the drift.
- All approaches stay far inside the time limit of 100 µs, so this data does not test how they behave when time is short.
