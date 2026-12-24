# The live detector

Real network traffic of the practice network inside one Windows laptop, read from the network card: a small website,
twelve visitors played by programs, and safe attacks. 3 rounds were recorded with the attacks in different
orders; every round is judged by a new detector that starts from the 250 connections before it. In a round, each attack
comes twice, from two addresses. The person was simulated: correct answers, 6 seconds after the question. Every version
judged the same recording. Script: `research_testbed/scripts/live_report.py`.

## Attack connections called an attack

Mean over the rounds, lowest and highest round in brackets. The first time includes the seconds before the answer.

| Version | Port scan, first time | Port scan, second time | Password guessing, first time | Password guessing, second time | Request flood, first time | Request flood, second time |
|---|--:|--:|--:|--:|--:|--:|
| ours | 74.6 % (74 % to 75 %) | 100.0 % (100 % to 100 %) | 69.7 % (53 % to 93 %) | 92.1 % (91 % to 93 %) | 89.5 % (74 % to 99 %) | 97.3 % (95 % to 99 %) |
| model alone | 82.1 % (74 % to 97 %) | 99.8 % (99 % to 99 %) | 69.0 % (52 % to 92 %) | 89.1 % (84 % to 92 %) | 89.0 % (74 % to 98 %) | 96.3 % (94 % to 98 %) |
| no crowd | 74.6 % (74 % to 75 %) | 99.9 % (99 % to 100 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) |
| learn once | 99.9 % (99 % to 100 %) | 99.9 % (99 % to 100 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) |
| one wrong answer | 56.6 % (21 % to 75 %) | 100.0 % (100 % to 100 %) | 52.1 % (0 % to 93 %) | 92.0 % (90 % to 93 %) | 59.7 % (30 % to 99 %) | 98.4 % (98 % to 99 %) |

- **ours**: the detector of the Live page. **model alone**: what its own model says, without looking up the answers.
- **no crowd**: the same detector without the three numbers about the sender. One wrong password looks like one login.
- **learn once**: the deep network trained on all 2,099,976 connections of 2017, then frozen.
- **one wrong answer**: the first question about an attack is answered "normal", and nobody corrects it. When the attack
  has come 300 times within a minute, the detector asks again by itself.

## Ordinary visits called an attack

| Version | Visits | Called an attack | Share |
|---|--:|--:|--:|
| ours | 4,524 | 0 | 0.00 % |
| model alone | 4,524 | 61 | 1.35 % |
| no crowd | 4,524 | 1 | 0.02 % |
| learn once | 4,524 | 56 | 1.24 % |
| one wrong answer | 4,524 | 0 | 0.00 % |

The harmless backup was never called an attack by ours. It raised one question a round.

## How fast the person answers

Share of the first attack that is caught (ours).

| Answer after | Port scan | Password guessing | Request flood |
|---|--:|--:|--:|
| 2 seconds | 90.6 % (90 % to 91 %) | 76.9 % (58 % to 93 %) | 94.8 % (90 % to 99 %) |
| 6 seconds | 74.6 % (74 % to 75 %) | 69.7 % (53 % to 93 %) | 89.5 % (74 % to 99 %) |
| 15 seconds | 38.6 % (38 % to 39 %) | 46.4 % (19 % to 93 %) | 76.3 % (38 % to 99 %) |
| 30 seconds | 0.0 % (0 % to 0 %) | 31.7 % (0 % to 95 %) | 62.3 % (0 % to 94 %) |

## The same detector on another network

The recorded lab network of CIC-IDS2017, whole days. Here the detector is never told whether it was right. The first
10,000 connections of a day count as normal, and a simulated person answers its questions, one at a time, 30
seconds each, always correctly. 10,000 and the group size of 15 were chosen on Tuesday and Wednesday.
Script: `research_testbed/scripts/live_on_lab.py`.

| Day | Use | Attacks | Caught | Waiting for an answer | Missed | False alarms | Questions | of them about normal traffic | Questions an hour |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tuesday | development | 6,933 | 98.3 % | 1.0 % | 45 | 40 (0.01 %) | 83 | 80 | 10 |
| Wednesday | development | 171,645 | 93.5 % | 5.4 % | 1,992 | 2,937 (0.93 %) | 88 | 75 | 10 |
| Thursday | held out | 71,907 | 53.7 % | 5.2 % | 29,561 | 393 (0.14 %) | 104 | 96 | 13 |
| Friday | held out | 254,946 | 98.9 % | 0.8 % | 846 | 132 (0.05 %) | 97 | 91 | 12 |

**Thursday failed, and one answer did it.** 28,906 of the missed connections go back to one question: fifteen connections of
one computer to eleven ports, two thirds of them refused. The dataset calls that computer's connection normal, so the person
said "normal". The port scan that came later looked the same and was let through.

By attack, on the held-out days:

| Attack | Connections | Caught | Waiting for an answer | Questions |
|---|--:|--:|--:|--:|
| Infiltration (Thursday) | 36 | 5.6 % | 2.8 % | 1 |
| Infiltration - Portscan (Thursday) | 71,767 | 53.8 % | 5.2 % | 7 |
| Web Attack - Brute Force (Thursday) | 73 | 0.0 % | 1.4 % | 0 |
| Web Attack - SQL Injection (Thursday) | 13 | 0.0 % | 0.0 % | 0 |
| Web Attack - XSS (Thursday) | 18 | 0.0 % | 0.0 % | 0 |
| Botnet (Friday) | 736 | 0.0 % | 1.0 % | 0 |
| DDoS (Friday) | 95,144 | 98.1 % | 1.9 % | 2 |
| Portscan (Friday) | 159,066 | 99.8 % | 0.1 % | 4 |

### After Thursday: it asks again

Since then the detector does not believe "normal" for ever. If a group it was told is normal comes 20 times as often, it
asks once more. All four days with that rule, everything else unchanged. **Thursday gave the idea, so this is no fair test
for Thursday any more**; the other days show what the rule costs.

| Day | Use | Attacks | Caught | Waiting for an answer | Missed | False alarms | Questions | of them asked again | Questions an hour |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tuesday | after | 6,933 | 98.3 % | 1.0 % | 43 | 45 (0.01 %) | 85 | 2 | 10 |
| Wednesday | after | 171,645 | 93.5 % | 5.4 % | 1,992 | 2,937 (0.93 %) | 88 | 0 | 10 |
| Thursday | after | 71,907 | 91.1 % | 7.6 % | 964 | 863 (0.31 %) | 105 | 2 | 13 |
| Friday | after | 254,946 | 98.9 % | 0.8 % | 846 | 132 (0.05 %) | 97 | 0 | 12 |

## Limits

- One laptop, one practice network, attacks we wrote ourselves at a fixed pace. The visitors are programs.
- The person was simulated in every table here. Real people hesitate and make mistakes.
- A slow attacker, with no more connections than a busy visitor, looks like one. So do the first 10 to 25 connections of
  every new attacker.
- An attack during the learning time would be learned as normal.
