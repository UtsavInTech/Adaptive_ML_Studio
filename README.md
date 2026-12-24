<div align="center">

<img src="docs/logo.svg" width="76" alt="AdaptiveML Studio" />

# AdaptiveML Studio

**A model that keeps up with concept drift, on a device too small to learn all the time.**

[![Status](https://img.shields.io/badge/status-research%20prototype-1d5fc4)](#project-status)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![River](https://img.shields.io/badge/River-0.26.1-0f766e)](https://riverml.xyz/)
[![FastAPI](https://img.shields.io/badge/FastAPI-SSE-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)

</div>

![Three models and one drift in a recorded afternoon. The model that learned once turns red when a new attack begins; ours catches it and spends little computing time before.](docs/assets/drift.jpg)

*Real traffic of a research network, Friday 7 July 2017. At 15:56 a new kind of attack begins: concept drift. Up: attacks caught. Down, red: attacks missed. The lines at the bottom show what each model spends: ours, in blue, works little while nothing changes.*

## The idea

A model is trained once, but real data keeps changing. This is called **concept drift**, and it makes the model wrong.

| Way to live with drift | What happens |
|---|---|
| **Learn once**, then never again | Fast, but wrong after a drift |
| **Learn from everything**, all the time | Keeps up, but needs more computing time than a small device has |
| **Ours: learn when it matters** | Little work while nothing changes, full work when drift starts. Keeps up, and fits |

Our [review paper](docs/paper/Paper_159_Revised_Manuscript.pdf) compares 20 studies and proposes a framework for this, with five rules, and left it untested. This project builds the framework, tests the rules, measures what every step costs, and replaces the rules with a controller of our own.

Network attacks are our example of drift, because it is known exactly when each one started.

## Results

### Accuracy and latency under drift

Thursday and Friday of a recorded week, 909,633 connections. Both days bring attacks that the days before did not have. The controller was designed on Tuesday and Wednesday and run unchanged on these two days.

| Approach | Attacks caught | False alarms | Mistakes a day | Time per connection (limit: 100 µs) |
|---|--:|--:|--:|--:|
| Learn once, trained on all earlier days | 31.3% | 0.89% | 86,730 | not timed on the same computer |
| Learn from everything | 96.9% | 0.18% | 3,843 | 151 µs, 51% over |
| Rules from our review paper | 98.6% | 0.29% | 2,155 | 148 µs, 48% over |
| **Ours** | **98.6%** | **0.25%** | **2,005** | **82 µs, inside** |

The time includes the learning. It was measured on an Apple M1 laptop. Repeated on a Windows laptop, ours needed 44% less time than the paper's rules (45% on the first) and made the same number of mistakes.

### What our review paper left open, and what we found

| Open in the paper | What we did | What we found |
|---|---|---|
| Its five rules had not been tested | Ran them on two days with new attacks | They keep up with drift, but run 48% over the time limit |
| Which step of the pipeline costs the most? | Timed every step in the same run | Preparing the data and learning take 93% of the time, checking for drift about 1% |
| How to react to drift and to limited resources together? | A controller that puts a price on computing time | **As many attacks caught, with 45% less time** |
| Results of different studies cannot be compared | The same data, computer and time limit for every approach | A second laptop agrees |
| Energy, and a real small device | Not done | Still open |

### Fast and slow drift, on other data

Attacks start suddenly. So the same approaches, unchanged, also ran on two small datasets that have nothing to do with networks. Drift was added at five places in each: at once, or over 2,000 rows. Share of right answers afterwards:

| | Electricity: fast drift | slow drift | without | Room occupancy: fast drift | slow drift | without |
|---|--:|--:|--:|--:|--:|--:|
| Learn once | 42% | 46% | 60% | 85% | 79% | 99% |
| Learn from everything | 70% | 74% | 79% | 94% | 91% | 99% |
| Rules from our review paper | 79% | 80% | 81% | 98% | 96% | 97% |
| **Ours** | **78%** | **78%** | 80% | **98%** | **98%** | 96% |

Ours keeps up with slow drift as with fast drift, and so do the paper's rules. **But it saves no time here:** a row has 8 or 5 measurements instead of 83, so there is little work to skip. And on the calm data without a drift it is right three points less often than learning from everything, more than half of it because of one false alarm. [Report](research_testbed/reports/slow_drift/report.md)

### Does the idea work in a deep network too?

Yes. The controller decides when to learn, not what does the learning. Two days as above; every model that keeps learning starts each day from 1,000 connections; times are for one core of the Windows laptop, learning included.

| | Attacks caught, Thursday | Friday | Mistakes a day | Time per connection |
|---|--:|--:|--:|--:|
| Deep network that learned once, from all earlier days | 0% | 99% | 39,111 | not measured |
| Ours, a small tree | 98% | 99% | 2,005 | 87 µs |
| Deep network that learns from everything | 99% | 99% | 734 | 30 µs |
| **Ours, a deep network: learns when it matters** | **99%** | **99%** | **745** | **18 µs** |

A bigger model does not solve drift: it has to keep learning. With our idea it learns from 36% of the traffic. The deep networks that keep learning are written with NumPy, a compiled library, and our tree is plain Python, so the times are not a verdict on the two. [Report](research_testbed/reports/deep/report.md)

**What this does not show**

- **No small device has run it.** The time limit is our assumption, imposed in software on a laptop. Energy was not measured.
- **One recorded network,** one week of 2017, is where the time is saved. On data with few measurements ours keeps up with drift but saves nothing.
- **The right answer comes at once** in these tests. With answers an hour late, learning from everything catches 14% on Thursday and nothing on Friday.
- **Very rare attacks** are mostly missed, by every approach.
- The learning methods are standard. What is ours is the controller, which decides when and how much they learn.

Every number is in [research_testbed/reports](research_testbed/reports). The app reads its figures from the same files.

## Live demo

The same idea on a laptop's own network traffic, with the deep network inside. Nobody gives it the right answer there. When something appears that resembles nothing it knows, it asks a person, once, and learns from the answer.

![Two deep networks judge the same real traffic of one laptop. The one that learned once turns red when the attacks change; ours stays blue after asking a person, and its effort drops whenever nothing new happens.](docs/assets/live.jpg)

*Real traffic on our laptop, judged by two deep networks of the same size. The first studied 2.1 million recorded connections and then stopped learning. Ours started from nothing a minute earlier. Light blue: ours is asking a person. The strip at the bottom is its effort: dark after something new, pale once it has been right for a while.*

Five rounds in a practice network inside the laptop, recorded after the design was fixed, with a simulated person who answers correctly after 6 seconds:

| Attack connections caught | Deep network that learned once | Ours, first time | Ours, second time |
|---|--:|--:|--:|
| Port scan | 100% | 75% | **over 99%** |
| Password guessing | 0% | 76% | **94%** |
| Request flood | 0% | 89% | **99%** |
| Ordinary visits called an attack | 165 of 7,555 | **0 of 7,555** | |

**It matters who visits while it learns.** In one session a very busy visitor hid the password guessing, and an earlier version caught only 31% of it the second time. That is repaired. With 18 different learning times it now catches 93% on average and 90% at worst; with visitors four times as busy, 84%.

**On the recorded days, without any right answers,** its first version caught 99% on Friday and 54% on Thursday, where one wrong answer let a port scan through. It now asks again when something it was told is normal comes 20 times as often, and catches 99% on Friday and 92% on Thursday. Thursday gave the idea, so that is no fair test of it any more.

It has watched only a practice network inside one laptop: the connections are real, but programs play the visitors and we wrote the attacks. [Report](research_testbed/reports/live/report.md)

## The app

| Page | What it shows |
|---|---|
| **Home** | What concept drift is, an afternoon with a drift that plays on the page, and the comparison in one table |
| **How it works** | What drift does to a model, the pipeline and the five rules from our review paper, our controller, and the words a listener may ask about |
| **Results** | Accuracy and latency, where the time goes, what the paper left open and what we found, and what it does not show |
| **Live demo** | The same idea on this computer's own traffic. Windows only; a recorded session plays anywhere |
| **Advanced** | The afternoon with a time slider, tools for running your own tests, saved runs, reports and the technical reference |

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

The Live demo adds three processes, so that only one short file has administrator rights:

```mermaid
flowchart LR
    NET["Practice network<br/>website · visitors · attacks<br/>127 addresses only"] -- "real packets" --> RD["reader.py<br/>administrator<br/>keeps sizes, times, addresses"]
    RD -- "records, no content" --> DET["Detector process<br/>connections → judge → ask → learn"]
    DET -- "state, 4 times a second" --> API["FastAPI server"]
    API --> UI["Live demo page"]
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
| **G5** Adaptation rarely reacts to drift *and* resources | The paper's five rules, and our controller, react to both. Ours gives every connection the effort it is worth at the current price of computing time |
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

**The Live demo** needs Windows. When you press *Start watching*, Windows asks whether Python may make changes: the detector reads network packets, and Windows allows that only to administrators. It reads the practice network inside the computer and nothing else. The design, and what went wrong on the way, is in [live_detector.md](research_testbed/research/live_detector.md).

**The comparison with deep learning** needs an NVIDIA card and its own environment; see [research_testbed/deep/requirements.txt](research_testbed/deep/requirements.txt).

## Datasets

- **CIC-IDS2017, corrected version** (Liu et al., 2022): 2,099,976 connections over five days, 83 measurements each, with dated attacks. All main results use it.
- **SEA concepts**: made-up data in which the change happens at a known row, for the *Drift playground*. How the change is placed is in [docs/stage4_feasibility.md](docs/stage4_feasibility.md).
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

A research prototype. The pipeline, the paper's rules, the controller, the measurements and the app are implemented and tested. The next steps are a run on a real small device with its energy measured (the kit is in [research_testbed/device](research_testbed/device), not yet used on one), and fewer false alarms on calm data.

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
