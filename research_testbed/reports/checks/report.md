# Late answers and human confirmations

The learner that learns from everything, seed 11, all rows of each day, warm-up 1,000. The right answer to a
connection arrives one hour after it, by the dataset's own clock. With “a person”, one person is asked about at
most 60 connections an hour, takes 30 seconds each, and each answer is used for similar connections until the
ordinary answers arrive. **The person is simulated: the answers are the dataset's labels, so they are always
right.** Settings were chosen on Tuesday and Wednesday and frozen before Thursday and Friday were run. Not yet
combined with the effort controller. Full record: `research_testbed/research/human_checks.md`.

| Day | Use | Answers | Attacks caught | Attacks missed | False alarms | Mistakes | Questions |
|---|---|---|--:|--:|--:|--:|--:|
| Tuesday | development | late | 0.1 % | 6,925 of 6,933 | 0.02 % | 6,975 | — |
| Tuesday | development | late + person | 98.3 % | 119 of 6,933 | 0.04 % | 245 | 54 |
| Wednesday | development | late | 0.5 % | 170,717 of 171,634 | 0.34 % | 171,144 | — |
| Wednesday | development | late + person | 88.7 % | 19,312 of 171,634 | 0.58 % | 20,048 | 69 |
| Thursday | held out | late | 13.6 % | 62,163 of 71,907 | 0.19 % | 62,721 | — |
| Thursday | held out | late + person | 92.0 % | 5,780 of 71,907 | 0.62 % | 7,563 | 40 |
| Friday | held out | late | 0.0 % | 254,946 of 254,946 | 0.00 % | 254,958 | — |
| Friday | held out | late + person | 75.3 % | 62,950 of 254,946 | 0.27 % | 63,733 | 58 |

Runs:

- tuesday, late: `20261223-134408-575882-experiment-checks-base-tuesday-h1`
- tuesday, late + person: `20261223-135007-462774-experiment-checks-groups-tuesday-h1`
- wednesday, late: `20261223-134409-818975-experiment-checks-base-wednesday-h1`
- wednesday, late + person: `20261223-135008-521814-experiment-checks-groups-wednesday-h1`
- thursday, late: `20261223-135141-912731-experiment-checks-base-thursday-h1`
- thursday, late + person: `20261223-135144-447162-experiment-checks-groups-thursday-h1`
- friday, late: `20261223-135143-167593-experiment-checks-base-friday-h1`
- friday, late + person: `20261223-135510-032815-experiment-checks-groups-friday-h1`
