# How to explain and present this project

Read part 1 until you can say it without looking. Part 2 is the presentation, about twelve minutes.
Part 3 is the questions you should expect. The app follows the same order: Home, Live, Results, How it
works.

---

## Part 1. What the project is

### In one sentence

> We built a cyber-attack detector that keeps learning. It works hard only when something changes, and
> when it meets something it has never seen, it asks a person, once.

### In thirty seconds

> Attacks change. A detector that learned once misses the new ones, even a deep network that studied 2.1
> million connections. A detector that learns from every connection keeps up, but needs more computing
> time than a small device has. Ours does little work while the traffic is normal and full work when
> something changes. And it is not only a study: it runs live. It reads the real traffic of this laptop,
> notices an attack it has never seen, asks me one question, and catches that attack from then on.

### What happens on the Live page

1. **A small network runs inside the laptop:** a college website and twelve visitors. The visitors are
   programs, but their connections are real ones, made by Windows itself.
2. **The detector watches for less than a minute.** What it sees counts as normal.
3. **You launch an attack.** The detector is not told.
4. **It notices** that something resembles nothing it knows, and asks: is this an attack?
5. **You answer.** It learns from the whole group at once and catches the rest.
6. **You launch the same attack again**, from another computer. This time it asks nothing.

### The detectors

| Name | What it does | What happens |
|---|---|---|
| **Learn once** (light grey) | Learns, then never again. On the Live page it is a deep network trained on the graphics card | Good on attacks like the ones it learned, blind to others |
| **Learn from everything** (dark grey) | Full effort on every connection | Keeps up, but too slow for a small device |
| **Ours** (blue) | Full effort only when something changes; asks when it does not know | Keeps up, and fits |

**Colours:** blue always means ours, and light blue means "ours has noticed and is asking". Red means an
attack was missed, or time ran over the limit. Amber means a false alarm.

**A tree or a network?** Ours is an idea about *when* to learn. It works with either:

- In the recorded tests a small **decision tree** does the learning, because it suits a tiny device.
- On the Live page a **neural network** does, because it makes fewer mistakes. It has the same size as the
  one that learned once. So the two rows differ in one thing only: one of them has stopped learning.

Take care with the word "network". Say "deep network" or "neural network" for the detector, and "college
network" or "practice network" for the computers.

### Numbers to remember

| Number | What it is |
|---|---|
| **0%** | How much of our password guessing and our flood the deep network that learned once caught live, after 2.1 million recorded connections |
| **100%, 95%, 99%** | What ours caught of the port scan, the password guessing and the flood, the second time they came |
| **2 of 4,495** | Ordinary visits that ours called an attack. The one that learned once: 104 |
| **3** | Questions it asked in a round of eight events |
| **0% and 99%** | Thursday's recorded attacks, caught by a deep network that learned once, and by one of the same size that kept learning |
| **98.6%, with 45% less computing time** | Two recorded days: the same attacks caught as with the rules from our own paper |
| **82 µs against a limit of 100** | Its time per connection there. The rules needed 148. A µs is a millionth of a second |

### Where it comes from

1. Our review paper proposed five rules for detectors on small devices, and said they were untested.
2. We tested them on 2.1 million recorded connections. They caught the attacks but were too slow.
3. So we designed our own controller, the part that decides how much work to do.
4. Then we took it off the recording, to real traffic, where nobody tells it the right answer.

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
4. Go through the Live page once, alone, the evening before.

**The Windows box.** When you press "Start watching", Windows asks whether Python may make changes. Click
**Yes**. If you see no box, look for a flashing shield in the taskbar.

**If anything fails:** the Live page has "Play a recorded session". It needs no permission and no server,
and shows a real session, second by second.

### Home (1 minute)

Say the thirty-second version. Point at the picture:

> Two neural networks of the same size judge the same real traffic from this laptop. Up means caught, red
> means missed. The first studied 2.1 million connections and then stopped learning. Ours started from
> nothing, a minute earlier.

### Live (5 minutes)

> **Known weakness, not repaired yet.** If one visitor happens to be very busy during the learning minute, the
> detector takes password guessing for ordinary traffic. It then asks late and misses most of it, also the second
> time (31% instead of 95%). This happened with 1 of 19 learning minutes we tried. In front of the panel, play the
> recorded session, or start with the port scan.

| Do | Say while it happens |
|---|---|
| Press **Start watching**, click Yes | "Windows asks because our detector reads network traffic. Only one short file has that right. It keeps sizes, times and addresses, never the content." |
| Wait (about 40 seconds) | "It is learning what normal looks like here. It knows nothing about this network yet." |
| **Password guessing** | "I am now trying 300 passwords. Nobody tells the detector." |
| The question appears. Read it aloud | "One computer, fifteen logins in a second or two. An ordinary visitor opens about five connections in ten seconds. Is it an attack?" Press **Y** |
| The blue row fills | "One answer, and it catches the rest. The row above is the deep network that learned once. It is red all the way: every one of these looks like a normal login to it." |
| **Request flood** | "A different attack. It recognises the behaviour and asks nothing." |
| **Night backup** | "This one is harmless, but the detector cannot know that. It asks." Press **N** |
| **Password guessing** again | "The same attack from another computer. Look at the address. No question this time." |

If somebody wants to try: open <http://127.0.0.10> on the laptop and click around. Those visits appear in
the list as "you", about 15 seconds after the last click.

If you press the wrong key, stay calm. The page says so and offers to change the answer. If you do nothing,
the detector asks again by itself after a few seconds: "You said this was normal. Since then it came 300
times." That is worth showing on purpose, with the port scan.

If there is time, point at the strip under our row:

> This is its effort. Dark means it learns from everything. It does that after a mistake, or after my answer.
> Once it has been right 500 times in a row, it relaxes, and the strip turns pale. That is our idea.

### Results (3 to 4 minutes)

- **The recorded days.** "Four approaches, same traffic, on two days we never used while building it. Only
  ours has a full bar on the left and stays left of the dashed line on the right." (The link below the table
  replays one afternoon of it, if somebody wants to see more.)
- **Without any right answers.** "On that lab network, too, we let it run with nobody telling it the
  truth, only a person answering about 12 questions an hour. On Friday it caught 99%. On Thursday only
  54%, because one answer misled it. Since then it asks again when something it was told is normal
  suddenly becomes much more."
- **Why not simply a bigger model.** "We tried, on a graphics card. Trained once, the best ones caught
  nothing on Thursday and 99% on Friday. You cannot know which day you will get. A deep network of the same size
  that *keeps* learning catches 99% on both days. With our idea it learns from a third of the traffic, in 40%
  less time, with as few mistakes. That is the one you just saw live."

### How it works (1 minute)

> It has three levels of effort. It goes up when its guesses start failing or the traffic changes. Live,
> it also looks at how busy each sender is, because one wrong password looks like one normal login.

### Close

> We took an untested idea from our own review paper, tested it, found where it fails, and built
> something that works on real traffic. We have shown its limits as openly as its results.

---

## Part 3. Questions to expect

### About the live detector

**Is this real or a simulation?**
The traffic is real: real connections, made by Windows' own network code, read from the packet feed. The
people are imitated: programs play the visitors, and we wrote the attacks. It all stays inside the laptop.

**Does it just remember the attacker's address?**
No. Addresses are never an input. Every practice attack comes from a new address, and a test in the project
proves that changing the address changes nothing.

**What does it look at?**
83 measurements of each connection, such as how long it lasted and how much was sent, the same 83 as in the
dataset. And three about the sender: how many connections it made in ten seconds, to how many ports, and how
many were refused.

**Why are the first few connections missed?**
The first 10 to 25 look like an ordinary visitor. Only when more come can anybody tell.

**What if the person answers wrongly?**
Then it is wrong too. Two things help. If something it was told is normal comes 20 times as often, it asks
again by itself. And the answer can be changed at any time: it learns again from the same connections, and no
trace of the mistake is left.

**Did that ever go wrong?**
Yes, in our own test. On the recorded Thursday one "normal" about fifteen odd connections waved a whole port
scan through, and it caught only 54%. That is why it now asks again. With that rule it catches 91%, but
Thursday gave us the idea, so we do not count it as a fair test.

**What if an attack happens while it is learning?**
It would take it for normal. That is why it is started at a quiet moment. Every detector that learns what is
normal has this weakness.

**What about slow attacks?**
One password every few seconds looks like a normal visitor. It would miss that.

**Can it watch the college network?**
It has not. It has watched only the network inside this laptop. Watching other people's traffic also needs
their permission.

**Is reading traffic not dangerous?**
It keeps only addresses, sizes, times and flags, and only of the practice network. The content is dropped in
the first step.

### About deep learning

**Why not use deep learning?**
We do. Both detectors on the Live page are deep networks of the same size: two hidden layers, 55,000 weights.
One studied 2.1 million connections and stopped. Ours starts from nothing and keeps learning.

**Is that really deep, with two layers?**
It is a small one, but yes: more than one hidden layer. We also tried three layers with up to 512 units, and a
network with a memory for what came before. Learned once, they missed Wednesday's new attacks just the same.

**Does learning once never work?**
It works when the next attack resembles an earlier one. We trained such a network on all earlier days of the
recorded week, on an RTX 5050. It caught 0% of Thursday's attacks and 99% of Friday's.

**Is ours a tree or a network?**
What we designed decides *when* to learn, and it works with both. We first built it around a small tree, for a
tiny device, and tested it against the rules of our paper. Then we put it into a neural network, because that makes
fewer mistakes: 745 a day against 2,005 on the recorded days, both told the right answers.

**What does your idea bring to the deep network?**
After a mistake it learns from everything, until it has been right 2,000 times in a row. Then 1 block of
connections in 20 is enough. (On the Live page it is 500 times. The rule is twice as many as it learned at the
start.) On the two test days it learned from about a third of the traffic and needed
18 µs per connection instead of 30. It made 745 mistakes a day, against 734 when it learns from everything.

**Is the deep network really better than the tree on the Live page?**
By itself, clearly: it called 10 of 13,485 ordinary visits attacks, the tree 249. With the person's answers the
two are close, because most connections are recognised from the answers. The deep network is also about four times faster.

**Does it need a graphics card?**
No. The card trained the one that learned once. Ours learns on one core of the processor while it watches.

### About the idea

**What is new here?**
Four things. The first test of our paper's five rules. A measurement of which step costs the most, which our
paper had left open. A controller that decides how hard to work on each connection. And a detector that
starts on a network it does not know and learns from a few answers. The learning methods themselves are
standard; we did not invent them.

**Has nobody done this before?**
The closest work we found (RCCDA, 2025) decides only whether to update a model. Ours controls every step,
reacts to change, and keeps hard limits. Asking a person about chosen cases is known as active learning. We
found no work that combines these, but we cannot be certain.

**What is concept drift?**
The technical name for the traffic changing, so that what the model learned no longer fits.

**How does it know that something changed?**
In the recorded tests: its own mistakes rise, or the traffic starts switching between normal and attack. A
standard alarm called ADWIN watches the mistakes. On the Live page it is simpler: one mistake, or one answer from
the person.

### About the recorded test

**Is the recorded traffic real?**
It was recorded on a research lab's network (CIC-IDS2017, corrected version). The attacks were real tools.
The normal traffic came from programs that imitate office users.

**Did you test on the data you tuned on?**
No. We designed the controller on Tuesday and Wednesday and ran it unchanged on Thursday and Friday.

**Why do you not give the accuracy?**
Because it is misleading here. Attacks come in long bursts, so repeating the last answer is right 98.7% of
the time. We count mistakes: repeating makes 5,646 a day, ours 2,005.

**Does it always make fewer mistakes than the rules?**
No. On the small device they are about equal. On the very small device ours makes about 31% fewer. On every
full day we tested, it needed less time.

**The pages show different times. Why?**
They were measured on different computers. The main results come from an Apple M1 laptop. On this Windows
laptop ours needed 44% less time than the rules, against 45% there. Compare the detectors with each other,
not the microseconds.

### About the limits

**Did you run it on a small device?**
No. We assumed a limit (5,000 connections a second, half of the processor) and imposed it in software. A kit
for a Raspberry Pi is ready but has not been used on one. Energy was not measured.

**What does it miss?**
Slow attacks, and very rare ones: kinds with fewer than about 100 connections in the recorded week.

**Is this ready for a company?**
No. It has seen one recorded lab network and one practice network.

### About the work

**What did each of you do?** Prepare this together: names, and one sentence each.

**What did you try that failed?**
Plenty, and we wrote it down (`research_testbed/research/live_detector.md`). For example, after learning an
attack it forgot what normal looked like and called 37% of ordinary visits attacks. Now it practises old
ordinary connections in between.

**What would you do next?**
Watch a real network with its owner's permission, let real people answer the questions, and run it on a
Raspberry Pi.

---

## What not to say

- Not "deep learning does not work". Ours is a deep network. Say "learning once works only when the next attack
  resembles an earlier one".
- Not "the network is much better than the tree" about the Live page. Say "by itself it is; with the answers
  they are close".
- Not "it caught 99% without any right answers" alone. Say Friday's 99% and Thursday's 54% together.
- Not "it detects every new attack". Say "it noticed the three we launched, and asked".
- Not "tested on a real network". Say "real traffic of a practice network inside the laptop".
- Not "a new machine-learning algorithm". Say "a rule for when a standard learner learns, and when it asks".
- Not "tested on edge devices". Say "with a small device's limit, imitated on a laptop".

## Where each number comes from

| Number | File |
|---|---|
| Live: 100%, 95%, 99%, 2 of 4,495, 3 questions; tree against network | `research_testbed/reports/live/` |
| No right answers, lab network: 54%, 99% | `research_testbed/reports/live/` |
| 0% and 99% on Thursday, 745 and 734 mistakes, the random forest | `research_testbed/reports/deep/` |
| 98.6%, 82 µs, 148 µs, 45% | `research_testbed/reports/heldout/` |
| 98.7% (copying) | `research_testbed/reports/phase2/` |
| 44% on a second computer | `research_testbed/reports/second_computer/` |
| What was tried and failed | `research_testbed/research/live_detector.md`, `late_labels.md` |
| The recorded live session | `frontend/src/watch/recorded.json`, made by `research_testbed/scripts/export_live.py` |
| The Replay page's counts | `frontend/src/demo/friday.json`, made by `research_testbed/scripts/export_demo.py` |
