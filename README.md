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

![Three detectors watch the same traffic. When a new attack begins, the one that stopped learning misses more than half of it; ours misses almost none.](docs/assets/demo.jpg)

## The idea

A small device, such as a router, sees every connection that enters a network. It is a good place to spot attacks, but it is slow, and attacks change.

| Way to run a detector | What happens |
|---|---|
| **Learn once**, then never again | Fast, but misses new kinds of attack |
| **Learn from everything**, all the time | Catches them, but needs more computing time than the device has |
| **Ours: learn when it matters** | Little work on normal traffic, full work when something changes. Catches them, and fits |

Our review paper proposed five rules for detectors that must adapt on small devices, and left them untested. We tested them on 2.1 million recorded connections. They caught the attacks but were too slow, so we designed a controller that decides, connection by connection, how hard to work.

## Results

Thursday and Friday of the recorded week, 909,633 connections. The controller was designed on Tuesday and Wednesday and run unchanged on these two days.

| Approach | Attacks caught | False alarms | Mistakes a day | Time per connection (limit: 100 µs) |
|---|--:|--:|--:|--:|
| Learn once, trained on all earlier days | 31.3% | 0.89% | 86,730 | not timed on the same computer |
| Learn from everything | 96.9% | 0.18% | 3,843 | 151 µs, 51% over |
| Rules from our review paper | 98.6% | 0.29% | 2,155 | 148 µs, 48% over |
| **Ours** | **98.6%** | **0.25%** | **2,005** | **82 µs, inside** |

The detector that learned once caught 99% of Friday's port scan, which resembled one it had learned, and 0.2% of Friday's DDoS, which was new.

These times were measured on an Apple M1 laptop. Repeated on a Windows laptop, ours needed 44% less time than the paper's rules (45% on the first) and made the same number of mistakes.

**What this does not show**

- No real device has run it. The time limit is our assumption, imposed in software on a laptop. Energy was not measured.
- In these tests the detector is told the right answer straight after each guess. When the answer comes an hour late, learning almost stops working. Letting it ask a person about 40 to 58 connections a day brought most of it back, with a simulated person who is always right, and not yet combined with our controller.
- One lab network, one week, recorded in 2017. The attacks were real tools; the normal traffic came from programs that imitate office users.
- The learning methods are standard. What is new is the controller.

Every number is in [research_testbed/reports](research_testbed/reports). The app reads its figures from the same files.

## The app

| Page | What it shows |
|---|---|
| **Home** | The idea, one picture and one table |
| **Demo** | A new attack arriving, live on your computer in about a minute. A recording of a real run plays without the server or the dataset |
| **Results** | The comparison, why it can be trusted, and what it does not show |
| **How it works** | The three levels of effort, and the words a listener may ask about |
| **Advanced** | Tools for running your own tests, saved runs, reports and the technical reference |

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

The network dataset is not in the repository. [data/README.md](data/README.md) says where to get it and how to prepare it (`scripts/prepare_cicids2017.py`). Without it, the demo plays its recording and every page except the testbed still works.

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

A research prototype. The detector, the controller, the measurements and the app are implemented and tested. The next steps are combining our controller with asking a person, a second network, and a run on a real small device (the kit is in [research_testbed/device](research_testbed/device), not yet used on one).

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
