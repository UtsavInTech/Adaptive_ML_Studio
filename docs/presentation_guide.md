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

### Numbers to remember

| Number | What it is |
|---|---|
| **0%** | How much of our password guessing and our flood the deep network caught live, after 2.1 million recorded connections |
| **100%, 92%, 97%** | What ours caught of the port scan, the password guessing and the flood, the second time they came |
| **0 of 4,524** | Ordinary visits that ours called an attack. The deep network: 56 |
| **3** | Questions it asked in a round of eight events |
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

> Both rows judge the same real traffic from this laptop. Up means caught, red means missed. The first is
> a deep network that studied 2.1 million connections and then stopped learning.

### Live (5 minutes)

| Do | Say while it happens |
|---|---|
| Press **Start watching**, click Yes | "Windows asks because our detector reads network traffic. Only one short file has that right. It keeps sizes, times and addresses, never the content." |
| Wait (about 40 seconds) | "It is learning what normal looks like here. It knows nothing about this network yet." |
| **Password guessing** | "I am now trying 300 passwords. Nobody tells the detector." |
| The question appears. Read it aloud | "One computer, fifteen logins in a second or two. An ordinary visitor opens about five connections in ten seconds. Is it an attack?" Press **Y** |
| The blue row fills | "One answer, and it catches the rest. The grey row above is the deep network. It is red all the way: every one of these looks like a normal login to it." |
| **Request flood** | "A different attack. It recognises the behaviour and asks nothing." |
| **Night backup** | "This one is harmless, but the detector cannot know that. It asks." Press **N** |
| **Password guessing** again | "The same attack from another computer. Look at the address. No question this time." |

If somebody wants to try: open <http://127.0.0.10> on the laptop and click around. Those visits appear in
the list as "you", about 15 seconds after the last click.

If you press the wrong key, stay calm. The page says so and offers to change the answer. If you do nothing,
the detector asks again by itself after a few seconds: "You said this was normal. Since then it came 300
times." That is worth showing on purpose, with the port scan.

If there is time, point at the strip under our row:

> This is its effort. Pale means little work, dark means full work. It works hard when something changes and
> relaxes afterwards. That is the idea of our controller.

### Results (3 to 4 minutes)

- **The recorded days.** "Four approaches, same traffic, on two days we never used while building it. Only
  ours has a full bar on the left and stays left of the dashed line on the right." (The link below the table
  replays one afternoon of it, if somebody wants to see more.)
- **Without any right answers.** "On that lab network, too, we let it run with nobody telling it the
  truth, only a person answering about 12 questions an hour. On Friday it caught 99%. On Thursday only
  54%, because one answer misled it. Since then it asks again when something it was told is normal
  suddenly becomes much more."
- **Why not simply a bigger model.** "We tried, on a graphics card. Trained once, the best ones caught
  nothing on Thursday and 99% on Friday. You cannot know which day you will get. A deep network that
  *keeps* learning makes fewer mistakes than our small tree. And with our idea it also becomes a third
  cheaper. That is our next step."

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
We compared, on an RTX 5050. Trained once on all earlier days, a deep network caught 0% of Thursday's
attacks and 99% of Friday's, because Friday's resembled earlier ones. What matters is to keep learning.

**And a deep network that keeps learning?**
It makes fewer mistakes than ours: about 917 a day against 2,005, both starting fresh each day. On one core
of this laptop it needs about 71 µs per connection, learning included. Ours needs about 87.

**So yours is worse?**
Our *learner* is simpler. What we designed is the decision *when* to learn, and that is not tied to a learner.
With our idea the same deep network learns from only 34% of the traffic, needs about 48 µs instead of
71, and makes about 1,111 mistakes a day. That is about half the mistakes of our tree, in about half the time.
We found this at the end of the project. It is where we would go next.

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
Its own mistakes rise, or the traffic starts switching between normal and attack. A standard alarm called
ADWIN watches the mistakes.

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
Put our controller on top of the deep network in the live detector, watch a real network with its owner's
permission, and run it on a Raspberry Pi.

---

## What not to say

- Not "deep learning does not work". Say "learning once works only when the next attack resembles an earlier
  one". A deep network that keeps learning is better than our small tree.
- Not "it caught 99% without any right answers" alone. Say Friday's 99% and Thursday's 54% together.
- Not "it detects every new attack". Say "it noticed the three we launched, and asked".
- Not "tested on a real network". Say "real traffic of a practice network inside the laptop".
- Not "a new machine-learning algorithm". Say "a controller for a standard learner".
- Not "tested on edge devices". Say "with a small device's limit, imitated on a laptop".

## Where each number comes from

| Number | File |
|---|---|
| Live: 100%, 92%, 97%, 0 of 4,524, 3 questions | `research_testbed/reports/live/` |
| No right answers, lab network: 54%, 99% | `research_testbed/reports/live/` |
| Deep networks and the random forest | `research_testbed/reports/deep/` |
| 98.6%, 82 µs, 148 µs, 45% | `research_testbed/reports/heldout/` |
| 98.7% (copying) | `research_testbed/reports/phase2/` |
| 44% on a second computer | `research_testbed/reports/second_computer/` |
| What was tried and failed | `research_testbed/research/live_detector.md`, `late_labels.md` |
| The recorded live session | `frontend/src/watch/recorded.json`, made by `research_testbed/scripts/export_live.py` |
| The Replay page's counts | `frontend/src/demo/friday.json`, made by `research_testbed/scripts/export_demo.py` |
