<div align="center">

<img src="docs/logo.svg" width="76" alt="AdaptiveML Studio" />

# AdaptiveML Studio

**A cyber-attack detector that keeps learning, on a device too small to learn all the time.**

[![Status](https://img.shields.io/badge/status-research%20prototype-1d5fc4)](#project-status)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![River](https://img.shields.io/badge/River-0.26.1-0f766e)](https://riverml.xyz/)
[![FastAPI](https://img.shields.io/badge/FastAPI-SSE-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)

</div>

![Two detectors judge the same real traffic of one laptop. The network that learned once turns red when the attacks change; ours stays blue after asking a person, and its effort drops whenever nothing new happens.](docs/assets/live.jpg)

*Real traffic on our laptop, judged by two neural networks of the same size. The first studied 2.1 million recorded connections and then stopped learning. Ours started from nothing a minute earlier. Up: attacks caught. Down, red: attacks missed. Light blue: ours is asking a person. The strip at the bottom is its effort: dark after something new, pale once it has been right for a while.*

## The idea

A small device, such as a router, sees every connection that enters a network. It is a good place to spot attacks, but it is slow, and attacks change.

| Way to run a detector | What happens |
|---|---|
| **Learn once**, then never again | Fast, but misses new kinds of attack |
| **Learn from everything**, all the time | Catches them, but needs more computing time than the device has |
| **Ours: learn when it matters** | Little work on normal traffic, full work when something changes. Catches them, and fits |

It also runs live, with a small neural network inside. It reads the real traffic of a laptop, learns in less than a minute what is normal there, and when something appears that resembles nothing it knows, it asks a person one question and learns from the answer.

Our review paper proposed five rules for detectors that must adapt on small devices, and left them untested. We tested them on 2.1 million recorded connections. They caught the attacks but were too slow, so we designed a controller that decides, connection by connection, how hard to work.

## Results

### Live, on a laptop

Three rounds of real traffic in a practice network inside the laptop. Both detectors are neural networks of the same size. One studied the recorded week and stopped. Ours starts every round from nothing and keeps learning.

| Attack connections caught | Deep network that learned once | Ours, first time | Ours, second time |
|---|--:|--:|--:|
| Port scan | over 99% | 74% | **100%** |
| Password guessing | 0% | 74% | **95%** |
| Request flood | 0% | 90% | **99%** |
| Ordinary visits called an attack | 104 of 4,495 | **2 of 4,495** | |

The first time includes the seconds until the person answered. It asked three questions a round. The second time every attack came from another address, and it asked nothing.

**This depends on the learning minute.** In a later session one visitor happened to be very busy while the detector was learning. It then took password guessing for ordinary traffic and caught only 31% of it the second time. Replayed with 19 different learning minutes, this happened with one of them. It is not repaired yet.

### On another network, with nobody giving right answers

The live detector's first version on two whole days of a recorded research network (CIC-IDS2017), never told whether it was right, with a simulated person who answers its questions, about 12 an hour:

| | Attacks caught | False alarms |
|---|--:|--:|
| Friday | **98.9%** | 0.05% |
| Thursday | **53.7%** | 0.14% |

Thursday failed because of one answer: "normal" about a small group waved a similar port scan through. The detector now asks again when something it was told is normal comes 20 times as often. With that rule it catches 91.1% on Thursday and 98.9% on Friday, but Thursday gave the idea, so that is no fair test of it any more. [Report](research_testbed/reports/live/report.md)

### The controller, on the recorded week

Thursday and Friday, 909,633 connections. The controller was designed on Tuesday and Wednesday and run unchanged on these two days. Here every detector is told the right answer after each guess.

| Approach | Attacks caught | False alarms | Mistakes a day | Time per connection (limit: 100 µs) |
|---|--:|--:|--:|--:|
| Learn once, trained on all earlier days | 31.3% | 0.89% | 86,730 | not timed on the same computer |
| Learn from everything | 96.9% | 0.18% | 3,843 | 151 µs, 51% over |
| Rules from our review paper | 98.6% | 0.29% | 2,155 | 148 µs, 48% over |
| **Ours** | **98.6%** | **0.25%** | **2,005** | **82 µs, inside** |

These times were measured on an Apple M1 laptop. Repeated on a Windows laptop, ours needed 44% less time than the paper's rules (45% on the first) and made the same number of mistakes.

### Would a bigger model do better?

Trained once on every earlier day on an RTX 5050, a deep network caught 0% of Thursday's attacks and 99% of Friday's; a random forest 0% and 98%. Learning once works only when the next attack resembles an earlier one.

A deep network of the same size that **keeps learning** catches 99% on both days. Our idea is not tied to the small tree, so we built it into such a deep network too. All three start each day from 1,000 connections; times are for one core of the Windows laptop, learning included.

| | Mistakes a day | Time per connection |
|---|--:|--:|
| Ours, a small tree | 2,005 | 87 µs |
| Deep network that learns from everything | 734 | 30 µs |
| **Ours, a deep network: it learns only when it matters** | **745** | **18 µs** |

It learns from 36% of the traffic. This is the neural network inside the live detector. It is written with NumPy and needs neither PyTorch nor a graphics card. NumPy is a compiled library and our tree is plain Python, so the times are not a verdict on the methods. [Report](research_testbed/reports/deep/report.md)

**What this does not show**

- **No small device has run it.** The time limit is our assumption, imposed in software on a laptop. Energy was not measured.
- **Live, it has watched only a practice network inside one laptop.** The connections are real, but programs play the visitors and we wrote the attacks. No college or company network has used it.
- **The person was simulated** in every measurement. One wrong answer can cost a lot, as Thursday showed.
- **Slow attacks** look like ordinary visitors, and very rare ones are mostly missed.
- One recorded lab network, one week of 2017.
- The learning methods are standard. What is ours is the controller, and the way the live detector asks and learns.

Every number is in [research_testbed/reports](research_testbed/reports). The app reads its figures from the same files.

## The app

| Page | What it shows |
|---|---|
| **Home** | The idea, one picture and one table |
| **Live** | The detector on this computer's own traffic. You launch safe attacks and answer its questions. Windows only; a recorded session plays anywhere |
| **Results** | The comparison, why it can be trusted, and what it does not show |
| **How it works** | The three levels of effort, how it learns when nobody gives it the right answer, and the words a listener may ask about |
| **Advanced** | A replay of one recorded attack with three detectors side by side, tools for running your own tests, saved runs, reports and the technical reference |

One colour rule holds everywhere: blue is ours, red is trouble, amber is a false alarm, grey is everything else.

To explain or present the project, read [docs/presentation_guide.md](docs/presentation_guide.md).

## Architecture

How the system is put together:

```mermaid
flowchart LR
    UI["Browser<br/>React · uPlot"] -- REST --> API["FastAPI server"]
    API -- "SSE ≈4 Hz" --> UI
    API -- mp.Queue --> ENG["Engine worker<br/>one process per trial"]
    PS["Resource sampler<br/>psutil, outside the engine"] -.-> ENG
    ENG --> RES[("results/experiments/&lt;id&gt;<br/>plain files, no database")]
```

The Live page adds three processes, so that only one short file has administrator rights:

```mermaid
flowchart LR
    NET["Practice network<br/>website · visitors · attacks<br/>127 addresses only"] -- "real packets" --> RD["reader.py<br/>administrator<br/>keeps sizes, times, addresses"]
    RD -- "records, no content" --> DET["Detector process<br/>connections → judge → ask → learn"]
    DET -- "state, 4 times a second" --> API["FastAPI server"]
    API --> UI["Live page"]
    UI -- "Yes, an attack / No" --> API --> DET
```

- The **engine runs in its own process**, so the web server cannot distort its timings and the CPU/memory figures belong to the engine alone.
- Per sample: `preprocess → select → predict → (label arrives) → detect → decide/adapt → learn`. A decision taken on one sample takes effect before the next is predicted.
- Full design and the deviations from the original diagrams: [docs/architecture.md](docs/architecture.md).

## Research context

The review found that adaptive techniques exist for every stage of a stream pipeline, but rarely together (Table III):

| Gap | Addressed here |
|---|---|
| **G1** Components are rarely integrated into one pipeline | Preprocessing, online feature selection, drift detection, adaptation, prediction and monitoring run as one pipeline on one stream |
| **G2 / G3** Accuracy is evaluated without its computational cost | Every accuracy figure is produced together with per-stage latency, CPU, memory and model size in the same run |
| **G4** Complete pipelines are rarely evaluated under edge constraints | Partially — a **simulated** constrained profile; real hardware would be needed for more |
| **G5** Adaptation rarely reacts to drift *and* resources | A rule-based governor changes the update stride and the feature count under a measured budget |
| **G6** Studies are hard to compare | One config schema, fixed seeds, isolated trials, result bundles with environment and hashes, and a re-run reproducibility check |

## Installation

```bash
# macOS, Linux (Python 3.11 or newer)
python3.11 -m venv backend/.venv
backend/.venv/bin/pip install -e "backend[dev]"
cd frontend && npm install
```

```powershell
# Windows
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\pip install -e "backend[dev]"
cd frontend; npm.cmd install
```

The network dataset is not in the repository. [data/README.md](data/README.md) says where to get it and how to prepare it (`scripts/prepare_cicids2017.py`). Without it, the replay plays its recording and every page except the testbed still works.

## Shared controller comparison

CLI stress runs and the web backend now use `backend/adaptiveml/controller.py` for
per-instance drift response, latency feature reduction and accuracy refresh (paper
R1/R3/R4 subset). The previous block governor has been removed from the runtime.
CPU/energy gating and memory-recovery rules are not part of this subset.

Run `backend/.venv/bin/python scripts/compare_controllers.py` to launch static,
drift-only and unified policies concurrently on both local Kaggle snapshots.
Install plotting dependencies with `uv pip install --python backend/.venv/bin/python -e './backend[plots]'`.

[Measured comparison and PNG/SVG presentation plots](docs/assets/controller-comparison-20261014T193730390999Z/README.md).
Concurrent timings include machine contention; the report also identifies warm-up spikes.

## Running locally

Two terminals, from the project folder.

```bash
# macOS, Linux
cd backend && PYTHONHASHSEED=0 .venv/bin/uvicorn adaptiveml.api.app:app --port 8000
cd frontend && npm run dev
```

```powershell
# Windows
cd backend; $env:PYTHONHASHSEED='0'; .venv\Scripts\python.exe -m uvicorn adaptiveml.api.app:app --port 8000
cd frontend; npm.cmd run dev
```

Then open <http://localhost:5173>.

**The Live page** needs Windows. When you press *Start watching*, Windows asks whether Python may make changes: the detector reads network packets, and Windows allows that only to administrators. It reads the practice network inside the computer and nothing else. The design, and what went wrong on the way, is in [live_detector.md](research_testbed/research/live_detector.md).

**The comparison with deep learning** needs an NVIDIA card and its own environment; see [research_testbed/deep/requirements.txt](research_testbed/deep/requirements.txt).

## Datasets

- **CIC-IDS2017, corrected version** (Liu et al., 2022): 2,099,976 connections over five days, 83 measurements each, with dated attacks. All main results use it.
- **SEA concepts**: made-up data in which the change happens at a known row, for the *Change playground*. How the change is placed is in [docs/stage4_feasibility.md](docs/stage4_feasibility.md).
- **ELEC2 and UCI room occupancy**: two small real datasets for *Compare methods*. Restore them with `scripts/prepare_kaggle.py`; see [data/README.md](data/README.md).

## Experiment configuration

One schema serves the UI, the API and the CLI, and the resolved configuration of every run is stored with its results.

```bash
cd backend
.venv/bin/python -m adaptiveml.experiments.run presets/experiments/compare_methods.yaml
```

Presets live in `backend/presets/` (`live/` and `experiments/`). Configurable: scenario, length, noise, drift position/width/intensity, stream rate, methods, learner, detector and its δ, adaptation policy, feature budget, resource profile, seeds and the evaluation windows.

## Metrics

Accuracy, F1, precision/recall · per-stage processing latency (p50/p95/p99) · model-update and adaptation time · throughput · response time and backlog for paced runs · CPU time per sample · process CPU and memory · model size · monitoring overhead, reported separately and never folded into the latency figures.

Reference "stability" computations (pre-drift, lowest after drift, post-adaptation, detection delay, recovery samples) are labelled as reference computations — there is no single agreed formula, so none is claimed.

## Benchmarking and validation

```bash
cd backend
.venv/bin/python -m adaptiveml.experiments.benchmark --reps 5      # raw engine, isolated trials
.venv/bin/python -m adaptiveml.experiments.feasibility             # the 7 go/no-go checks
.venv/bin/python -m adaptiveml.experiments.validation              # check 4b (pre-registered)
.venv/bin/python -m adaptiveml.experiments.sensitivity             # detection sensitivity sweep
```

Results land in timestamped folders under `results/` and are never overwritten. See [docs/performance.md](docs/performance.md) and [docs/stage4_feasibility.md](docs/stage4_feasibility.md).

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
cd frontend && npx vitest run && npx tsc --noEmit
```

## Project status

A research prototype. The detector, the controller, the measurements and the app are implemented and tested. The next steps are a real network with its owner's permission, real people answering the questions, and a run on a real small device (the kit is in [research_testbed/device](research_testbed/device), not yet used on one).

## Limitations

The main ones are under [Results](#results). In addition:

- Runs of the review's rules are not exactly repeatable, because those rules react to measured time. Ours decides from a cost model and gives the same predictions every time.
- Times depend on the computer and its load. Compare approaches measured in the same run, not across computers.
- Very rare attacks, with fewer than about 100 connections in the week, are mostly missed by every approach.
- There is no single agreed formula for "stability" or "computational overhead", so the app reports their parts and does not combine them.

## Documentation

| Document | What it covers |
|---|---|
| [docs/research_understanding.md](docs/research_understanding.md) | The paper, the gaps, and how this implementation relates to them |
| [docs/product_definition.md](docs/product_definition.md) | What the product is, who it serves, and what was deliberately left out |
| [docs/architecture.md](docs/architecture.md) | Architecture, interfaces, data contracts, execution semantics, amendments |
| [docs/stage4_feasibility.md](docs/stage4_feasibility.md) | The seven go/no-go checks, including the one that failed |
| [docs/performance.md](docs/performance.md) | Benchmarks, the optimisation log, and measurement caveats |
| [docs/presentation_guide.md](docs/presentation_guide.md) | How to explain and present the project, with likely questions |
| [docs/experiments.md](docs/experiments.md) | How to run experiments |
| [docs/ui_audit.md](docs/ui_audit.md) | The interface audit: issues, severities, fixes and verification |
| [docs/traceability.yaml](docs/traceability.yaml) | Component ↔ technique ↔ paper reference ↔ research gap |

## Team

Three workstreams: **Review / Literature** (survey, gaps, traceability sign-off), **Implementation — Utsav Kumar** (this platform), and **Research / Experimentation** (protocol, datasets, analysis, conclusions).
