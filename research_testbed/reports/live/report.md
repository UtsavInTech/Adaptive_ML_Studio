# The live detector

Real network traffic of the practice network inside one Windows laptop, read from the network card: a small website,
twelve visitors played by programs, and safe attacks. 5 rounds were recorded with the attacks in different
orders; every round is judged by a new detector that starts from the 250 connections before it. In a round, each attack
comes twice, from two addresses. The person was simulated: correct answers, 6 seconds after the question. Every version
judged the same recording. Script: `research_testbed/scripts/live_report.py`.

**All rounds were recorded after the design was fixed.** It was chosen on earlier recordings, among them one in which most of the password guessing was missed.

## Attack connections called an attack

Mean over the rounds, lowest and highest round in brackets. The first time includes the seconds before the answer.

| Version | Port scan, first time | Port scan, second time | Password guessing, first time | Password guessing, second time | Request flood, first time | Request flood, second time |
|---|--:|--:|--:|--:|--:|--:|
| ours | 74.5 % (74 % to 75 %) | 99.9 % (99 % to 100 %) | 76.0 % (63 % to 94 %) | 94.3 % (93 % to 95 %) | 88.6 % (73 % to 99 %) | 98.8 % (98 % to 99 %) |
| model alone | 78.5 % (74 % to 95 %) | 100.0 % (100 % to 100 %) | 75.9 % (63 % to 94 %) | 94.1 % (93 % to 95 %) | 88.6 % (73 % to 99 %) | 98.8 % (99 % to 99 %) |
| no crowd | 74.5 % (74 % to 75 %) | 99.9 % (99 % to 100 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) |
| learn once | 100.0 % (100 % to 100 %) | 99.9 % (99 % to 100 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) |
| one wrong answer | 63.7 % (21 % to 75 %) | 99.9 % (99 % to 100 %) | 50.1 % (0 % to 95 %) | 94.0 % (93 % to 95 %) | 56.2 % (29 % to 99 %) | 98.9 % (98 % to 99 %) |

- **ours**: the detector of the Live page. **model alone**: what its own model says, without looking up the answers.
- **no crowd**: the same detector without the three numbers about the sender. One wrong password looks like one login.
- **learn once**: a network trained on all 2,099,976 connections of 2017, then frozen. It is the same network as the one
  inside ours, with 256 and 128 units and the same 86 inputs. Ours starts every round knowing nothing.
- **one wrong answer**: the first question about an attack is answered "normal", and nobody corrects it. When the attack
  has come 300 times within a minute, the detector asks again by itself.

## Ordinary visits called an attack

| Version | Visits | Called an attack | Share |
|---|--:|--:|--:|
| ours | 7,555 | 0 | 0.00 % |
| model alone | 7,555 | 3 | 0.04 % |
| no crowd | 7,555 | 2 | 0.03 % |
| learn once | 7,555 | 165 | 2.18 % |
| one wrong answer | 7,555 | 0 | 0.00 % |

The harmless backup was never called an attack by ours. It raised one question a round.

## How much depends on the learning minute

The detector takes its first 250 connections for normal, so it matters who visits in that minute. In a live session on 25 December one
visitor made 16 connections in ten seconds. The detector then took password guessing for ordinary traffic and caught only 31 % of it
the second time. The cause: a sender's connections were counted only up to 30, so an attacker with 120 looked twice as busy, not eight times.
They are now counted up to 100.

To test that, every stretch of 250 visits in a row, from anywhere in the recording, was put before every round of attacks. Then again with
the twelve visitors merged into fewer, so that each is busier. Script: `research_testbed/scripts/live_learning_minutes.py`.

| Visitors | Sessions | Busiest while learning, connections in 10 s | Password guessing, second time | Request flood, second time | Visits called attacks |
|---|--:|--:|--:|--:|--:|
| as recorded | 90 | 14 | 93.2 % (lowest 90.3 %) | 98.6 % (lowest 98.0 %) | 0.00 % |
| 2 times as busy | 90 | 21 | 89.4 % (lowest 86.0 %) | 98.0 % (lowest 97.1 %) | 0.00 % |
| 3 times as busy | 90 | 28 | 86.6 % (lowest 81.7 %) | 97.4 % (lowest 96.3 %) | 0.01 % |
| 4 times as busy | 90 | 38 | 83.5 % (lowest 79.7 %) | 96.9 % (lowest 95.9 %) | 0.03 % |

It still has a limit: an attacker has to be clearly busier than the busiest visitor it learned. Tried separately with even busier
visitors, it still worked when one made 49 connections in ten seconds, and failed when one made 60 or more.


## How fast the person answers

Share of the first attack that is caught (ours).

| Answer after | Port scan | Password guessing | Request flood |
|---|--:|--:|--:|
| 2 seconds | 90.6 % (90 % to 91 %) | 85.6 % (79 % to 94 %) | 95.1 % (89 % to 99 %) |
| 6 seconds | 74.5 % (74 % to 75 %) | 76.0 % (63 % to 94 %) | 88.6 % (73 % to 99 %) |
| 15 seconds | 38.6 % (38 % to 39 %) | 55.2 % (27 % to 95 %) | 74.3 % (37 % to 99 %) |
| 30 seconds | 0.0 % (0 % to 0 %) | 37.8 % (0 % to 95 %) | 57.7 % (0 % to 99 %) |

## What sits inside: a network or a tree

The first version had the small tree of the main results inside. The same detector with each of them, on the same rounds,
each from three different starting points. "Alone" is what the model says without looking up the person's answers.

| Model | Port scan, second time | Password guessing, second time | Request flood, second time | Visits called attacks | Backup connections called attacks |
|---|--:|--:|--:|--:|--:|
| **Network**, with the answers | 99.9 % | 94.2 % | 98.8 % | 0 of 22,665 | 0 of 1,800 |
| Tree, with the answers | 99.9 % | 92.8 % | 98.5 % | 0 of 22,665 | 0 of 1,800 |
| Network, alone | 100.0 % | 94.0 % | 98.8 % | 8 of 22,665 | 19 of 1,800 |
| Tree, alone | 99.9 % | 87.0 % | 97.4 % | 210 of 22,665 | 75 of 1,800 |

- With the answers there is little between them, because most connections are recognised from the answers.
- Alone the network is clearly better: it has learned what the answers mean.
- Time per connection on one core of this laptop, learning included: network 44 µs, tree 179 µs.

## The same detector on another network

The recorded lab network of CIC-IDS2017, whole days. Here the detector is never told whether it was right. The first two
tables are from the first version, with the tree inside. The first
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

### Today's version, with the network inside

The detector as it is on the Live page now, and the same with the tree inside. Two things are new for both. Something unfamiliar is
called an attack only if the connection itself resembles one that a person called an attack. And a sender's connections in ten seconds
are counted up to 100 instead of 30, which the learning minutes above made necessary. It costs questions: it was 10 to 13 an hour. The
network's settings come from Tuesday, Wednesday and the practice network. The rule about asking again still comes from Thursday.

| Day | Inside | Attacks | Caught | Waiting for an answer | Missed | False alarms | Questions | of them about normal traffic | Questions an hour |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tuesday | network | 6,933 | 97.5 % | 1.9 % | 43 | 11 (0.00 %) | 119 | 116 | 15 |
| Tuesday | tree | 6,933 | 97.5 % | 1.9 % | 45 | 4 (0.00 %) | 119 | 116 | 15 |
| Wednesday | network | 171,645 | 95.0 % | 4.2 % | 1,397 | 2,869 (0.91 %) | 132 | 118 | 16 |
| Wednesday | tree | 171,645 | 94.9 % | 4.2 % | 1,469 | 2,840 (0.90 %) | 132 | 118 | 16 |
| Thursday | network | 71,907 | 92.2 % | 6.3 % | 1,063 | 1,061 (0.38 %) | 149 | 140 | 18 |
| Thursday | tree | 71,907 | 92.1 % | 6.3 % | 1,127 | 1,150 (0.41 %) | 149 | 140 | 18 |
| Friday | network | 254,946 | 98.9 % | 0.8 % | 854 | 37 (0.01 %) | 136 | 130 | 17 |
| Friday | tree | 254,946 | 98.9 % | 0.8 % | 862 | 39 (0.01 %) | 136 | 130 | 17 |

There is little between them here: with nobody giving right answers, most connections are recognised from the person's.

## Limits

- One laptop, one practice network, attacks we wrote ourselves at a fixed pace. The visitors are programs.
- The person was simulated in every table here. Real people hesitate and make mistakes.
- A slow attacker, with no more connections than a busy visitor, looks like one. So do the first 10 to 25 connections of
  every new attacker.
- An attack during the learning time would be learned as normal.
