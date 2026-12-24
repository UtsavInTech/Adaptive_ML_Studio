# How to explain and present this project

Read part 1 until you can say it without looking. Part 2 is the presentation, about twelve minutes. Part 3 is
the questions you should expect. The app follows the same order: Home, How it works, Results, Live demo.

---

## Part 1. What the project is

### In one sentence

> We built a machine-learning system that keeps up with concept drift, and decides for itself when learning is
> worth the computing time, so that it fits a small device.

### In thirty seconds

> A model is trained once, but real data keeps changing. This is called concept drift, and it makes the model
> wrong. If the model learns all the time, it stays right, but it needs more computing time than a small device
> has. Our review paper proposed a framework for this, with five rules, but it was untested. We built it and
> measured it. The rules keep up with drift, but they are too slow. So we designed our own controller. It does
> little work while nothing changes, and full work when drift starts. It catches the same attacks with 45% less
> computing time.

### What we did, in four steps

1. **We reviewed the research.** Our review paper compares 20 studies. None of them reports what every step of
   such a system costs. It was accepted at PAUL 2026.
2. **We built the pipeline from the paper and tested its five rules** on recorded network traffic.
3. **We measured the time of every step.** Nearly all of it goes into preparing the data and learning. Checking for
   drift costs almost nothing.
4. **We designed our own controller,** the part that decides how much work to do. We tested it on two days we had
   not used while building it.

### What we achieved: the numbers to remember

| Number | What it is |
|---|---|
| **31% against 98.6%** | Attacks caught over two days with new attacks: by a model that learned once, and by ours |
| **45% less computing time** | Ours against the five rules from our paper, with the same share of attacks caught |
| **82 µs, the limit is 100** | Time per connection, learning included. The rules need 148. A µs is a millionth of a second |
| **93% and 1%** | Share of the time that goes into preparing and learning, and into checking for drift |
| **909,633** | Connections in the test, from two days we had kept aside |

### Three ways to live with drift

| Name | What it does | What happens |
|---|---|---|
| **Learn once** (light grey) | Learns from earlier data, then never again | Fast, but wrong after a drift |
| **Learn from everything** (dark grey) | Full effort on every piece of data | Keeps up, but too slow for a small device |
| **Ours** (blue) | Full effort only when something changes | Keeps up, and fits |

The **rules from our review paper** are the fourth. They learn from everything too, and react to drift on top.

**Colours:** blue always means ours. Red means an attack was missed, or time ran over the limit. Amber means a
false alarm.

### Why network attacks?

> They are our example of drift. When a new kind of attack starts, the old pattern no longer fits. And we know
> exactly when each one started, so we can see whether a model keeps up.

The topic is drift, latency and cost. If a question pulls you into cyber-security, come back with that sentence.

---

## Part 2. The presentation (about twelve minutes)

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
4. Go through all four pages once, alone, the evening before.

Home, How it works and Results need no server and no data. If the first terminal fails, they still work.

**With your slides:** they tell the same story (the paper, the rules R1 to R5, the total adaptation cost, the test on
held-out days). Show the slides first, then the app from Home on. The slides say the rules ran 42 to 94% over the budget:
that is the range over both device sizes and both days. The app shows 48% for the small device, on average. Both are right.

### Home (3 minutes)

Say the thirty-second version. Then press **See drift happen**. It plays for 40 seconds:

| On the screen | Say |
|---|---|
| An attack they all know | "Three models judge the same recorded traffic. All three know this attack, a port scan, and catch it. From here on, the first one stops learning." |
| Normal traffic | "Now nothing new happens. Look at the blue line at the bottom: ours drops to about 60 microseconds. The dark one keeps learning from everything and needs three times as much." |
| **Concept drift: a new attack** | "Here is the drift. A new attack starts, at 15:56. The first model turns red: it misses more than half. Ours notices, the blue line jumps up, and it catches the attack." |
| The end | "Ours caught as many attacks as the model that learns from everything, with 41% less computing time." |

Scroll down to the table: "Over two full days it is the same picture. Only ours has a full bar on the left and
stays left of the dashed line on the right."

### How it works (3 minutes)

- **What drift does to a model.** "The same model, three attacks. The week's first port scan: it catches 0.6%.
  A second one the next day: 99%, because it had seen one. A new attack: 0.2%. It is not a bad model. The data
  changed."
- **One pipeline, five steps.** "This is the pipeline from our review paper. We built it."
- **The five rules.** "They are from our paper, too. They react when drift or a limit is noticed. In between, the
  model still learns from everything, so they are 48% over the time limit."
- **Our controller.** "So we decide for each connection how much work it gets. Low effort for two thirds of
  them, full effort for only 16%."

### Results (3 minutes)

- **The table.** "Two days that we never used while building. The rules and ours catch the same share of attacks.
  Ours needs 82 microseconds, the rules 148, and the limit is 100."
- **Where the time goes.** "Our paper left this question open. 93% goes into preparing the data and learning.
  Checking for drift takes about 1%. So noticing a change is cheap; reacting to everything is expensive."
- **What our paper left open.** Go through the table line by line. It is the summary of the whole project. Read the
  last line aloud, too: energy and a real small device are still open.
- **Fast and slow drift, on other data.** "We also tried electricity prices and room occupancy, with slow drift. Ours keeps up
  there. But it saves no time, because there is little work to skip. We show that openly."
- If there is time: "The idea is not tied to our small tree. In a deep network it saves 40% of the time, with as few
  mistakes."

### Live demo (2 minutes)

> So far, everything was recorded. This is the same idea live, on this laptop's own network traffic. Here nobody
> tells it the right answer. When it meets something new, it asks a person, once.

Two ways to show it:

- **The safe way:** press **Play a recorded session**, choose **2×**, and talk over it. It needs no permission.
- **Live:** press **Start watching** and click **Yes** in the Windows box. If you see no box, look for a flashing
  shield in the taskbar. It learns for about 40 seconds. Then press **Port scan**, and answer its question with
  **Y**. Press **Port scan** again: "The same attack from another computer. This time it asks nothing."

Point at the strip under our row: "This is its effort. Dark after something new, pale once it has been right for a
while. That is the whole idea of the project."

### Close

> We took an untested framework from our own review paper, built it, found where it is too slow, and designed a
> controller that keeps up with drift in 45% less time. We have shown its limits as openly as its results.

---

## Part 3. Questions to expect

### About concept drift

**What is concept drift?**
The data changes, so the pattern the model learned no longer fits.

**Is that the same as data drift?**
Not quite. Data drift means the inputs change. Concept drift means the link between the inputs and the right answer
changes, so the model becomes wrong. We watch the model's mistakes, so we react to the second.

**What kinds of drift are there?**
Sudden, gradual, incremental (a slow shift), and recurring, where an old pattern comes back. In the network traffic they are
mostly sudden, a new attack starts, and recurring, like Friday's port scan after Thursday's.

**Did you test slow drift?**
Yes, on two datasets that have nothing to do with networks: electricity prices and room occupancy. We added fast drift, and drift
that takes 2,000 rows. After a slow drift ours is right 78% of the time on electricity (80% without a drift) and 98% on room
occupancy (96%). The model that learned once drops to 46% and 79%. (Results page, "Fast and slow drift, on other data".)

**How do you detect it?**
By three signs: the model's own recent mistakes, a standard drift alarm called ADWIN that watches those mistakes, and
how often the data switches between normal and attack.

**Why not simply train the model again every night?**
A change at noon would go unnoticed until night. In the recorded afternoon ours missed 48 of the 17,375 connections of
the new attack.

### About latency and cost

**What do you count as latency?**
The computing time for one connection, from its arrival until the model has learned from it. Our review found that
studies rarely report the time for learning. We always include it.

**Where does ours save time?**
In the two expensive steps. Preparing falls from 67 to 30 µs, learning from 85 to 35 (Wednesday, against learning from
everything).

**Is it always inside the limit?**
On average over a day, on the small device: yes. Not in every moment. In the afternoon on the Home page it needs 58 µs
while nothing happens and 149 when the drift comes. On the very small device, Friday was 14% over.

**Where do the 100 µs come from?**
It is our assumption: a small device that sees 5,000 connections a second and may use half of its processor for this.

**And memory?**
All approaches need about the same, some 145 MB for the whole Python program. We did not improve that.

**And energy?**
Not measured. Our paper lists it as open, and it still is.

**The pages show different times. Why?**
They were measured on different computers. The main results come from an Apple M1 laptop. On this Windows laptop ours
needed 44% less time than the rules, against 45% there. Compare the models with each other, not the microseconds.

### About the rules and our controller

**What are the five rules?**
R1: adapt when there is drift. R2: adapt in a lighter way when time or memory is short. R3: use fewer measurements when
it takes too long. R4: learn harder when accuracy falls. R5: make the model smaller when memory runs full.

**Why were they too slow?**
They only react. In between, the model still learns from every connection, and that is where the time goes.

**What does your controller do differently?**
It decides for every connection how much work it gets: low, medium or full. A price on computing time keeps it inside
the limit. When it has spent too much, the price rises, and only connections that need effort get it. And it is repeatable: the
same data always gives the same decisions. The rules react to measured time, so two runs can differ.

**What is new here?**
Three things. The first test of our paper's five rules. A measurement of what every step costs. And a controller that
reacts to drift and to limited time together. The learning methods themselves are standard; we did not invent them.

**Has nobody done this before?**
The closest work we found (RCCDA, 2025) decides only whether to update a model. Ours controls every step, reacts to
drift, and keeps hard limits. We found no work that combines these, but we cannot be certain.

**Does it always make fewer mistakes than the rules?**
No. On the small device they are about equal. On the very small device ours makes about 31% fewer. On every full day
we tested, it needed less time.

### About the test

**What data is it?**
A week of traffic from a research lab's network (CIC-IDS2017, corrected version), 2.1 million connections. The attacks
were real tools. The normal traffic came from programs that imitate office users.

**Did you test on the data you tuned on?**
No. We designed the controller on Tuesday and Wednesday and ran it unchanged on Thursday and Friday.

**Why do you not give the accuracy?**
Because it is misleading here. Attacks come in long bursts, so repeating the last answer is right 98.7% of the time. We
count mistakes: repeating makes 5,646 a day, ours 2,005.

**Does the model get the right answer in real life?**
Usually not, or late. In our tests it is told after each guess. When the answers come an hour late, learning from
everything catches only 14% of Thursday's attacks and none of Friday's. The live demo tries another way: it asks a person.

**Does it work on other data?**
It keeps up with drift there, too, but it saves no time. A row has only 5 to 8 measurements there, a network connection has 83. So
there is little work to skip, and deciding costs about 10 µs itself. The saving needs data with many measurements.

**Is it better than your paper's rules on that data?**
No, about the same. Both recover from the drift. While it is still going on, the rules lose less on electricity, ours less in the
room data.

**Where did it do worse?**
On calm data without any drift. A false alarm put a fresh model in place that had seen only 1,248 rows, and it was wrong 195 times.
The alarm rang again, but our controller ignores alarms shortly after a change of model. That is the next thing to improve.

### About the deep network

**Why not use deep learning?**
We tried. A bigger model does not solve drift: a deep network trained once on all earlier days caught 0% of Thursday's
attacks and 99% of Friday's, because Friday's resembled earlier ones. One of the same size that keeps learning
catches 99% on both days.

**Does your idea work in a deep network?**
Yes. After a mistake it learns from everything, until it has been right 2,000 times in a row. Then 1 block of
connections in 20 is enough. It learned from about a third of the traffic, needed 18 µs per connection instead of 30,
and made 745 mistakes a day against 734.

**So why is your main result with a small tree?**
We designed the controller around the tree, for a tiny device, and compared it with the rules there. The deep network
came later and makes fewer mistakes: 745 a day against 2,005. It is the one in the live demo.

**Is that really deep, with two layers?**
It is a small one, but yes: more than one hidden layer. We also tried three layers with up to 512 units. Learned once,
they missed Wednesday's new attacks just the same.

### About the live demo

**Is this real or a simulation?**
The traffic is real: real connections, made by Windows' own network code. The people are imitated: programs play the
visitors, and we wrote the attacks. It all stays inside the laptop.

**Does it just remember the attacker's address?**
No. Addresses are never an input. Every practice attack comes from a new address.

**Why are the first few connections missed?**
They look like an ordinary visitor. Only when more come can anybody tell.

**What if the person answers wrongly?**
Then it is wrong too. If something it was told is normal comes 20 times as often, it asks again by itself. And the answer
can be changed at any time.

**Did that ever go wrong?**
Yes. On the recorded Thursday one "normal" about fifteen odd connections waved a whole port scan through, and it caught
only 54%. That is why it now asks again.

And one evening a very busy visitor hid the password guessing while it was learning: it caught only 31% of it the second
time. We found the cause, a count that stopped too early, and repaired it. With 18 different learning times it now
catches 93% on average and 90% at worst.

**Can it watch the college network?**
It has not. That would also need the permission of the people whose traffic it is.

### About the limits

**Did you run it on a small device?**
No. We assumed a limit and imposed it in software on a laptop. A kit for a Raspberry Pi is ready but has not been used.

**What does it miss?**
Very rare attacks, kinds with fewer than about 100 connections in the recorded week, and very slow ones.

### About the work

**What did each of you do?** Your slide "Team Members & Responsibilities" has one line per person. Everybody should be able to
say their own, and explain it.

**What did you try that failed?**
Plenty, and we wrote it down. One example: rule R3 says to use fewer measurements when it takes too long. At first it
cut 56 measurements down to 4 before it had seen a single attack, and the model never recovered.

**What would you do next?**
Run it on a Raspberry Pi and measure the energy. And stop false alarms from putting a model in place that knows too little.

---

## What not to say

- Not "we built a cyber-attack detector". Say "we built a system that keeps up with concept drift. Network attacks are our
  example".
- Not "a new machine-learning algorithm". Say "a controller that decides when and how much a standard model learns".
- Not "tested on edge devices". Say "with a small device's limit, imitated on a laptop".
- Not "always inside the limit". Say "on average over a day, on the small device".
- Not "it saves 45% on any data". Say "on network traffic, where every connection has 83 measurements".
- Not "deep learning does not work". Say "a bigger model does not solve drift; it has to keep learning".
- Not "tested on a real network" about the live demo. Say "real traffic of a practice network inside the laptop".

## Where each number comes from

| Number | File |
|---|---|
| 31%, 98.6%, 82 µs, 148 µs, 45% | `research_testbed/reports/heldout/` and `learn_once/` |
| 0.6%, 99%, 0.2% for one frozen model | `research_testbed/reports/learn_once/` |
| 93%, 1%, 67 to 30 µs, 85 to 35 µs | `research_testbed/reports/effort/` |
| 44% on a second computer | `research_testbed/reports/second_computer/` |
| Fast and slow drift: 78%, 80%, 98%, 96%, 46%, 79%, 195 mistakes | `research_testbed/reports/slow_drift/` |
| 98.7% (repeating the last answer) | `research_testbed/reports/phase2/` |
| The afternoon on Home: 58, 149 µs, 41%, 48 of 17,375 | `frontend/src/demo/friday.json`, made by `research_testbed/scripts/export_demo.py` |
| Deep network: 0%, 99%, 745, 734, 18 and 30 µs | `research_testbed/reports/deep/` |
| Live demo | `research_testbed/reports/live/` |
| What was tried and failed | `research_testbed/research/findings_from_results.md`, `live_detector.md`, `late_labels.md` |
