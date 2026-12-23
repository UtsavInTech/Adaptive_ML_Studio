# How to explain and present this project

Read part 1 until you can say it without looking. Part 2 is the ten-minute presentation. Part 3 is
the questions you should expect. The app follows the same order: Home, Demo, Results, How it works.

---

## Part 1. What the project is

### In one sentence

> We built a cyber-attack detector that keeps learning, and that works hard only when something
> changes, so it fits on a small device.

### In thirty seconds

> A small box, like a router, sees every connection that enters a network. We want it to spot attacks.
> The trouble is that attacks change. A detector that learned once misses the new ones. A detector that
> learns from every connection sees them, but needs more computing time than a small device has. Ours
> does little work while the traffic is normal and full work when something changes. It caught the same
> share of attacks as full effort, with 45% less computing time.

### The three detectors

Everything in the app compares these. Remember them and you can explain any picture in it.

| Name | What it does | What happens |
|---|---|---|
| **Learn once** (light grey) | Learns, then never again | Fast, but misses new attacks |
| **Learn from everything** (dark grey) | Full effort on every connection | Catches them, but too slow for the device |
| **Ours** (blue) | Full effort only when something changes | Catches them, and fits |

**Colours:** blue always means ours. Red always means trouble: an attack missed, or time over the
limit. Amber means a false alarm.

### Five numbers to remember

| Number | What it is |
|---|---|
| **0.2%** | Share of Friday's DDoS that "learn once" caught, after learning from every earlier day. This is why we keep learning. |
| **98.6%** | Attacks ours caught, over two days it was never tuned on. |
| **82 µs against a limit of 100** | Ours, per connection. The rules from our paper needed 148 µs, 48% too much. |
| **45%** | How much less computing time ours needs than those rules. |
| **65%** | Share of connections where ours chose low effort. That is where the time is saved. |

µs means microsecond, a millionth of a second.

### Where it comes from

1. Our review paper proposed five rules for detectors on small devices, and said they were untested.
2. We tested them on 2.1 million recorded connections. They caught the attacks but were too slow.
3. So we designed our own controller, the part that decides how much work to do.

---

## Part 2. The presentation (about ten minutes)

### Before you start

1. Plug the laptop in and close other programs.
2. Start the two servers, each in its own terminal, from the project folder:

   ```powershell
   cd backend; $env:PYTHONHASHSEED='0'; .venv\Scripts\python.exe -m uvicorn adaptiveml.api.app:app --port 8000
   ```

   ```powershell
   cd frontend; npm.cmd run dev
   ```

3. Open <http://localhost:5173>. For a projector, choose **Display → Larger**.
4. Run the demo once, so you know how it goes.

**If something breaks:** the demo page has "Play the recording instead". It needs no server and shows a
real run. Home, Results and How it works do not need the server either.

### Home (1 minute)

Say the thirty-second version. Then point at the picture:

> Each row is one detector watching the same traffic. Up means an attack caught. Down and red means an
> attack missed. This is a Friday afternoon. At 15:56 a new attack begins. Look at the first row: that
> detector had stopped learning.

### Demo (3 minutes)

Press **Start**. The first 15 seconds are learning; talk through them.

| On screen | Say |
|---|---|
| First, all three learn | "All three learn from the same 12,000 connections, with a real attack among them." |
| An attack they all know | "They have seen this attack, so all three catch it. From here, the first one stops learning." |
| Normal traffic | "Watch the blue line at the bottom. Ours eases off, because there is nothing new to learn." |
| A new attack | "Now a DDoS begins. None of them has seen one. The first detector starts missing. The blue line jumps: ours is working hard again." |
| The result | Read the two sentences at the top. |

You can drag the slider under the picture back to any moment to answer a question.

The microseconds change with how busy the laptop is. The percentage stays about the same.

### Results (4 minutes)

- **The table.** "Four approaches, same traffic. Only ours has a full bar on the left and stays left of
  the dashed line on the right."
- **Why keep learning.** "The first detector learned from every earlier day. It caught 99% of an attack
  like one it had seen, and 0.2% of the DDoS, which was new."
- **Why you can trust it.** "We never used Thursday and Friday while building it."
- **The weak spot.** Say this yourself, before they ask: "In our tests the detector is told the right
  answer at once. In real life the answer comes late, and then learning almost stops working. We tried
  letting it ask a person about 40 to 60 connections a day. That brought most of it back, but the person
  was simulated and we have not combined it with our controller yet."

### How it works (1 minute)

> It has three levels of effort. It goes up when its guesses start failing or the traffic changes. A
> price on computing time keeps the average inside the limit: spend too much, and the price goes up.

### Close

> We took an untested idea from our own review paper, tested it, found where it fails, and built
> something that fits the device. We have shown its limits as openly as its results.

---

## Part 3. Questions to expect

### About the idea

**What is new here?**
Three things. The first test of our paper's five rules. A measurement of which step costs the most,
which our paper had left open. And a controller that decides how hard to work on each connection. The
learning method itself is standard; we did not invent it.

**Has nobody done this before?**
The closest work we found (RCCDA, 2025) decides only whether to update a model. Ours controls every
step, reacts to change, and keeps hard limits. We found no work that combines these, but we cannot be
certain.

**How does it know that something changed?**
Its own mistakes rise, or the traffic starts switching between normal and attack. A standard alarm
called ADWIN watches the mistakes.

**What is concept drift?**
The technical name for the traffic changing, so that what the model learned no longer fits.

**Why not use the most accurate method?**
The best one we tested makes about a third of the mistakes but needs at least six times the computing
time. A small device cannot afford that.

### About the test

**Is this real traffic?**
It was recorded on a research lab's network (CIC-IDS2017, corrected version). The attacks were real
tools. The normal traffic came from programs that imitate office users.

**Did you test on the data you tuned on?**
No. We designed it on Tuesday and Wednesday and ran it unchanged on Thursday and Friday.

**Why do you not give the accuracy?**
Because it is misleading here. Attacks come in long bursts, so repeating the last answer is right 98.7%
of the time. We count mistakes: repeating makes 5,646 a day, ours 2,005.

**Does it always make fewer mistakes than the rules?**
No. On the small device they are about equal. On the very small device ours makes about 31% fewer. On
every full day we tested, it needed less time.

**Did you check it on another computer?**
Yes. The main results come from an Apple M1 laptop. On this Windows laptop ours needed 44% less time than
the rules, against 45% there, and made the same number of mistakes.

**Is it always faster?**
On average over a day, yes. During an attack it works as hard as the others, on purpose.

**The demo shows other times than the Results page. Why?**
They were measured on different computers. The main results come from an Apple M1 laptop. Compare the
detectors with each other, not the microseconds.

### About the limits

**Did you run it on a real device?**
No. We assumed a limit (5,000 connections a second, half of the processor) and imposed it in software.
A kit for a Raspberry Pi is ready but has not been used on one. Energy was not measured.

**In real life, who tells it the right answer?**
This is its biggest weakness. With answers one hour late, the plain learner caught 14% of Thursday's
attacks and none of Friday's. Asking a person raised that to 92% and 75%. When one answer in ten was
wrong, mistakes went up on every day. It is a promising direction, not a solution.

**What does it miss?**
Very rare attacks, with fewer than about 100 connections in the week. Every method here mostly misses
them.

**Is one dataset enough?**
Not for a general claim. A second network is the next step.

### About the work

**What did each of you do?** Prepare this together: names, and one sentence each.

**What would you do next?**
Combine asking a person with our controller, test on a second network, and run it on a Raspberry Pi.

---

## What not to say

- Not "a new machine-learning algorithm". Say "a controller for a standard learner".
- Not "tested on edge devices". Say "with a small device's limit, imitated on a laptop".
- Not "the most accurate". Say "the same attacks caught, with less computing time".
- Not "ready for real networks". The late answers show that it is not.

## Where each number comes from

| Number | File |
|---|---|
| 98.6%, 82 µs, 148 µs, 45%, 65% | `research_testbed/reports/heldout/` |
| 0.2%, 99% (learn once) | `research_testbed/reports/learn_once/` |
| 98.7% (copying) | `research_testbed/reports/phase2/` |
| 44% on a second computer | `research_testbed/reports/second_computer/` |
| Late answers, asking a person | `research_testbed/reports/checks/`, `research_testbed/research/human_checks.md` |
| The demo's counts | `frontend/src/demo/friday.json`, remade by `research_testbed/scripts/export_demo.py` |
