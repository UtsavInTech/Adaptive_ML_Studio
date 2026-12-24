# Would a bigger model do better?

Larger models on the recorded week, trained on this project's laptop with an NVIDIA RTX 5050. Trained on all days before
the test day, with the right answers. Settings chosen on Wednesday (Tuesday and Wednesday for the ones that keep learning),
then run once on Thursday and Friday; means of three runs. Script: `research_testbed/deep/compare.py`.

## Trained once, then frozen

| Model | Attacks caught, Thursday | Attacks caught, Friday | False alarms, Thursday | False alarms, Friday | Mistakes, Thursday | Mistakes, Friday |
|---|--:|--:|--:|--:|--:|--:|
| Our small tree, learned once | 0.6 % | 62.0 % | 0.09 % | 1.69 % | 71,744 | 101,716 |
| Random forest, 100 trees | 0.0 % | 97.9 % | 0.00 % | 0.00 % | 71,908 | 5,364 |
| Deep network | 0.0 % | 99.2 % | 0.06 % | 1.42 % | 72,066 | 6,156 |
| Deep network with a memory (GRU) | 0.0 % | 98.8 % | 0.00 % | 0.83 % | 71,918 | 5,418 |
| Autoencoder, studies only normal traffic | 0.2 % | 0.0 % | 0.11 % | 0.06 % | 72,099 | 255,103 |

- **Whether it works depends on the day.** Nothing about the model tells you beforehand. Thursday's attacks resembled nothing
  before them. Friday's resembled Wednesday's floods and Thursday's scan, and a strong model recognises those.
- On Wednesday, the day used to choose the settings, all 30 versions of these models missed nearly everything: the best
  made 169,997 mistakes on 171,645 attack connections.

## Kept learning

The first three had studied all earlier days before the day began. The ones marked "new each day", like ours, start from the
first 1,000 connections of the day: that is the fair comparison with ours.

| Model | Attacks caught, Thursday | Attacks caught, Friday | False alarms, Thursday | False alarms, Friday | Mistakes, Thursday | Mistakes, Friday |
|---|--:|--:|--:|--:|--:|--:|
| Deep network, keeps every connection | 99.6 % | 99.9 % | 0.04 % | 0.01 % | 414 | 135 |
| Deep network, keeps 5,000 connections | 99.4 % | 99.9 % | 0.08 % | 0.05 % | 684 | 278 |
| The same, with our idea: learns when it matters | 98.9 % | 99.9 % | 0.12 % | 0.06 % | 1,122 | 323 |
| Deep network, keeps 5,000 connections, new each day | 98.7 % | 99.8 % | 0.07 % | 0.06 % | 1,152 | 682 |
| The same, with our idea, new each day | 98.6 % | 99.7 % | 0.11 % | 0.08 % | 1,294 | 927 |
| **Ours** | 97.5 % | 99.7 % | 0.21 % | 0.29 % | 2,377 | 1,632 |

## What it costs without a graphics card

Time per connection on one core of this laptop's processor (Intel i7-14650HX), learning included, on Thursday's traffic. Each
connection is judged when it arrives; the learning is shared by its block of 32.

| Model | Time per connection | of it learning | Learns from | Connections it must keep | Memory for them |
|---|--:|--:|--:|--:|--:|
| Deep network, keeps every connection | 170 µs | 132 µs | 100 % of blocks | 1,552,419 | 522 MB |
| Deep network, keeps 5,000 connections | 71 µs | 34 µs | 100 % of blocks | 5,000 | 2 MB |
| The same, with our idea: learns when it matters | 48 µs | 12 µs | 26 % of blocks | 5,000 | 2 MB |
| **Ours** (Python, same laptop) | 82 µs | — | — | 2,000 | 0.7 MB |

- The two programs are not equally polished. The deep network's arithmetic runs in a compiled library that uses the
  processor's vector units; ours is a tree in plain Python. On a small device without such units the network would probably
  slow down more than the tree. That was not measured.
- Ours gets the right answer after every connection, the networks after every 32.

## What we built from it

The Live page's detector has such a network inside, written with NumPy so that it needs neither PyTorch nor a graphics card
(`backend/adaptiveml/watch/network.py`). It is new each day, and gets the right answers here. Three things differ from the versions
above:

- Every number is compared with what is usual on this network.
- Attacks and normal connections are practised in equal numbers.
- Our rule is simpler: after a mistake it learns from every block. Once it has been right 2,000 times in a row, 1 block in 20 is
  enough.

| Model | Attacks caught, Thursday | Attacks caught, Friday | False alarms, Thursday | False alarms, Friday | Mistakes, Thursday | Mistakes, Friday | Learns from | Time per connection |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| The live detector's network, learns from everything | 99.4 % | 99.9 % | 0.21 % | 0.07 % | 1,064 | 405 | 100 % of blocks | 30 µs |
| **The same with our idea**, as on the Live page | 99.4 % | 99.9 % | 0.16 % | 0.11 % | 934 | 556 | 36 % of blocks | 18 µs |

Means of three runs. All settings were chosen on Tuesday, Wednesday and the practice network. Thursday and Friday were run twice: the
first time with an earlier rule (781 mistakes a day), which was then replaced because of Tuesday and Wednesday.
Script: `research_testbed/scripts/network_on_days.py`.

## Limits

- One dataset. The networks saw the same 83 numbers as our detectors, not raw packets.
- The settings were searched over small grids. A specialist could tune further.
