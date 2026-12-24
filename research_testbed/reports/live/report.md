# The live detector

Real network traffic of the practice network inside one Windows laptop, read from the network card: a small website,
twelve visitors played by programs, and safe attacks. 5 rounds were recorded with the attacks in different
orders; every round is judged by a new detector that starts from the 250 connections before it. In a round, each attack
comes twice, from two addresses. The person was simulated: correct answers, 6 seconds after the question. Every version
judged the same recording. Script: `research_testbed/scripts/live_report.py`.

Rounds 1 and 2 were used to choose between designs. **All tables here show rounds 3, 4 and 5.** They were replayed twice: once with an
earlier rule for when the network learns, and once after that rule was changed because of other recordings. The results
hardly differ.

## Attack connections called an attack

Mean over the rounds, lowest and highest round in brackets. The first time includes the seconds before the answer.

| Version | Port scan, first time | Port scan, second time | Password guessing, first time | Password guessing, second time | Request flood, first time | Request flood, second time |
|---|--:|--:|--:|--:|--:|--:|
| ours | 74.5 % (74 % to 74 %) | 100.0 % (100 % to 100 %) | 73.9 % (63 % to 94 %) | 94.8 % (94 % to 96 %) | 90.5 % (74 % to 99 %) | 98.9 % (99 % to 99 %) |
| model alone | 82.6 % (74 % to 99 %) | 100.0 % (100 % to 100 %) | 73.8 % (63 % to 93 %) | 94.8 % (94 % to 95 %) | 90.6 % (74 % to 99 %) | 99.0 % (99 % to 99 %) |
| no crowd | 74.5 % (74 % to 74 %) | 100.0 % (100 % to 100 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) |
| learn once | 99.9 % (99 % to 100 %) | 100.0 % (100 % to 100 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) | 0.0 % (0 % to 0 %) |
| one wrong answer | 74.5 % (74 % to 74 %) | 100.0 % (100 % to 100 %) | 31.4 % (0 % to 94 %) | 94.9 % (94 % to 96 %) | 50.8 % (30 % to 68 %) | 98.9 % (99 % to 99 %) |

- **ours**: the detector of the Live page. **model alone**: what its own model says, without looking up the answers.
- **no crowd**: the same detector without the three numbers about the sender. One wrong password looks like one login.
- **learn once**: a network trained on all 2,099,976 connections of 2017, then frozen. It is the same network as the one
  inside ours, with 256 and 128 units and the same 86 inputs. Ours starts every round knowing nothing.
- **one wrong answer**: the first question about an attack is answered "normal", and nobody corrects it. When the attack
  has come 300 times within a minute, the detector asks again by itself.

## Ordinary visits called an attack

| Version | Visits | Called an attack | Share |
|---|--:|--:|--:|
| ours | 4,495 | 2 | 0.04 % |
| model alone | 4,495 | 4 | 0.09 % |
| no crowd | 4,495 | 1 | 0.02 % |
| learn once | 4,495 | 104 | 2.31 % |
| one wrong answer | 4,495 | 2 | 0.04 % |

The harmless backup was never called an attack by ours. It raised one question a round.

## How fast the person answers

Share of the first attack that is caught (ours).

| Answer after | Port scan | Password guessing | Request flood |
|---|--:|--:|--:|
| 2 seconds | 90.5 % (90 % to 90 %) | 84.3 % (79 % to 93 %) | 95.8 % (90 % to 99 %) |
| 6 seconds | 74.5 % (74 % to 74 %) | 73.9 % (63 % to 94 %) | 90.5 % (74 % to 99 %) |
| 15 seconds | 38.6 % (38 % to 39 %) | 50.3 % (27 % to 95 %) | 78.5 % (38 % to 99 %) |
| 30 seconds | 0.0 % (0 % to 0 %) | 31.7 % (0 % to 95 %) | 63.7 % (0 % to 99 %) |

## What sits inside: a network or a tree

The first version had the small tree of the main results inside. The same detector with each of them, on the same rounds,
each from three different starting points. "Alone" is what the model says without looking up the person's answers.

| Model | Port scan, second time | Password guessing, second time | Request flood, second time | Visits called attacks | Backup connections called attacks |
|---|--:|--:|--:|--:|--:|
| **Network**, with the answers | 100.0 % | 94.7 % | 98.9 % | 6 of 13,485 | 0 of 1,080 |
| Tree, with the answers | 100.0 % | 93.6 % | 98.6 % | 0 of 13,485 | 0 of 1,080 |
| Network, alone | 100.0 % | 94.8 % | 99.0 % | 10 of 13,485 | 35 of 1,080 |
| Tree, alone | 98.7 % | 87.8 % | 97.4 % | 249 of 13,485 | 3 of 1,080 |

- With the answers there is little between them, because most connections are recognised from the answers.
- Alone the network is clearly better: it has learned what the answers mean.
- Time per connection on one core of this laptop, learning included: network 43 µs, tree 190 µs.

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

The detector as it is on the Live page now, and the same with the tree inside. One rule is new for both: something unfamiliar is
called an attack only if the connection itself resembles one that a person called an attack. The network's settings come from
Tuesday, Wednesday and the practice network. The rule about asking again still comes from Thursday.

| Day | Inside | Attacks | Caught | Waiting for an answer | Missed | False alarms | Questions | of them about normal traffic | Questions an hour |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tuesday | network | 6,933 | 98.3 % | 1.0 % | 43 | 11 (0.00 %) | 85 | 82 | 10 |
| Tuesday | tree | 6,933 | 98.3 % | 1.0 % | 43 | 10 (0.00 %) | 85 | 82 | 10 |
| Wednesday | network | 171,645 | 93.5 % | 5.4 % | 2,011 | 2,904 (0.92 %) | 88 | 75 | 10 |
| Wednesday | tree | 171,645 | 93.4 % | 5.4 % | 2,049 | 2,845 (0.90 %) | 88 | 75 | 10 |
| Thursday | network | 71,907 | 91.1 % | 7.6 % | 947 | 743 (0.27 %) | 105 | 96 | 13 |
| Thursday | tree | 71,907 | 91.1 % | 7.6 % | 978 | 769 (0.27 %) | 105 | 96 | 13 |
| Friday | network | 254,946 | 98.9 % | 0.8 % | 846 | 38 (0.01 %) | 97 | 91 | 12 |
| Friday | tree | 254,946 | 98.9 % | 0.8 % | 851 | 51 (0.02 %) | 97 | 91 | 12 |

There is little between them here: with nobody giving right answers, most connections are recognised from the person's.

## Limits

- One laptop, one practice network, attacks we wrote ourselves at a fixed pace. The visitors are programs.
- The person was simulated in every table here. Real people hesitate and make mistakes.
- A slow attacker, with no more connections than a busy visitor, looks like one. So do the first 10 to 25 connections of
  every new attacker.
- An attack during the learning time would be learned as normal.
