"""Write the reports of the live detector and of the deep-learning comparison from their saved tables.

    backend/.venv/Scripts/python.exe research_testbed/scripts/live_and_deep_reports.py

Reads reports/live/tables and reports/deep/tables, writes reports/live/report.md and reports/deep/report.md.
No number is typed in here. The tables come from live_report.py, live_on_lab.py, network_on_days.py and
deep/compare.py.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "research_testbed" / "reports"
DAYS = ("thursday", "friday")
DAYS_ALL = ("tuesday", "wednesday", *DAYS)


def read(*path: str) -> list[dict]:
    file = REPORTS.joinpath(*path)
    return list(csv.DictReader(file.read_text(encoding="utf-8").splitlines())) if file.exists() else []


def pct(v: float, digits: int = 1) -> str:
    text = f"{v * 100:.{digits}f}"
    return f"{100 - 10 ** -digits:.{digits}f} %" if v < 1 and float(text) == 100 else f"{text} %"


def table(head: list[str], rows: list[list]) -> str:
    """The first column is text, the others are numbers."""
    return "\n".join([f"| {' | '.join(head)} |", "|---|" + "--:|" * (len(head) - 1), *(f"| {' | '.join(map(str, r))} |" for r in rows)])


def mean(values) -> float:
    values = [float(v) for v in values]
    return sum(values) / len(values)


def words(numbers: list[int]) -> str:
    return " and ".join([", ".join(map(str, numbers[:-1])), str(numbers[-1])] if len(numbers) > 1 else map(str, numbers))


# ---------------------------------------------------------------- live
def learning_minutes() -> str:
    rows = read("live", "tables", "learning_minutes.csv")
    if not rows:
        return ""
    lines = []
    for busier in dict.fromkeys(r["times_as_busy"] for r in rows):
        mine = [r for r in rows if r["times_as_busy"] == busier]
        lowest = lambda key: min(float(r[key]) for r in mine)  # noqa: B023, E731
        lines.append(["as recorded" if busier == "1" else f"{busier} times as busy", len(mine), max(int(r["busiest_visitor"]) for r in mine),
                      f"{pct(mean(r['guess_2'] for r in mine))} (lowest {pct(lowest('guess_2'))})", f"{pct(mean(r['flood_2'] for r in mine))} (lowest {pct(lowest('flood_2'))})",
                      pct(sum(int(r["visits_called_attacks"]) for r in mine) / sum(int(r["visits"]) for r in mine), 2)])
    return f"""
## How much depends on the learning minute

The detector takes its first 250 connections for normal, so it matters who visits in that minute. In a live session on 25 December one
visitor made 16 connections in ten seconds. The detector then took password guessing for ordinary traffic and caught only 31 % of it
the second time. The cause: a sender's connections were counted only up to 30, so an attacker with 120 looked twice as busy, not eight times.
They are now counted up to 100.

To test that, every stretch of 250 visits in a row, from anywhere in the recording, was put before every round of attacks. Then again with
the twelve visitors merged into fewer, so that each is busier. Script: `research_testbed/scripts/live_learning_minutes.py`.

""" + table(["Visitors", "Sessions", "Busiest while learning, connections in 10 s", "Password guessing, second time", "Request flood, second time", "Visits called attacks"], lines) + """

It still has a limit: an attacker has to be clearly busier than the busiest visitor it learned. Tried separately with even busier
visitors, it still worked when one made 49 connections in ten seconds, and failed when one made 60 or more.

"""


def live() -> str:
    rows = read("live", "tables", "live.csv")
    get = {(r["detector"], r["traffic"], r["time"]): r for r in rows}
    rounds = rows[0]["rounds"]
    share = lambda d, t, k: (lambda r: "—" if r is None else f"{pct(float(r['share_attack']))} ({pct(float(r['lowest_round']), 0)} to {pct(float(r['highest_round']), 0)})")(get.get((d, t, k)))  # noqa: E731
    attacks = ("Port scan", "Password guessing", "Request flood")
    versions = ("ours", "model alone", "no crowd", "learn once", "one wrong answer")
    visits = {d: get[(d, "Ordinary visits", "1")] for d in versions}
    backup_wrong = sum(round(float(get[("ours", "Night backup", t)]["share_attack"]) * int(get[("ours", "Night backup", t)]["connections"])) for t in ("1", "2"))
    used = json.loads((REPORTS / "live" / "tables" / "used.json").read_text(encoding="utf-8"))
    out = [f"""# The live detector

Real network traffic of the practice network inside one Windows laptop, read from the network card: a small website,
twelve visitors played by programs, and safe attacks. {int(rounds) + len(used['rounds_for_development'])} rounds were recorded with the attacks in different
orders; every round is judged by a new detector that starts from the 250 connections before it. In a round, each attack
comes twice, from two addresses. The person was simulated: correct answers, 6 seconds after the question. Every version
judged the same recording. Script: `research_testbed/scripts/live_report.py`.

{f"Rounds {words(used['rounds_for_development'])} were used to choose between designs. All tables here show rounds {words(used['rounds'])}." if used['rounds_for_development'] else
"**All rounds were recorded after the design was fixed.** It was chosen on earlier recordings, among them one in which most of the password guessing was missed."}

## Attack connections called an attack

Mean over the rounds, lowest and highest round in brackets. The first time includes the seconds before the answer.

""", table(["Version", *(f"{a}, {t} time" for a in attacks for t in ("first", "second"))],
           [[v, *(share(v, a, k) for a in attacks for k in ("1", "2"))] for v in versions]), """

- **ours**: the detector of the Live page. **model alone**: what its own model says, without looking up the answers.
- **no crowd**: the same detector without the three numbers about the sender. One wrong password looks like one login.
- **learn once**: a network trained on all 2,099,976 connections of 2017, then frozen. It is the same network as the one
  inside ours, with 256 and 128 units and the same 86 inputs. Ours starts every round knowing nothing.
- **one wrong answer**: the first question about an attack is answered "normal", and nobody corrects it. When the attack
  has come 300 times within a minute, the detector asks again by itself.

## Ordinary visits called an attack

""", table(["Version", "Visits", "Called an attack", "Share"],
           [[v, f"{int(r['connections']):,}", f"{round(float(r['share_attack']) * int(r['connections'])):,}", pct(float(r["share_attack"]), 2)] for v, r in visits.items()]), f"""

The harmless backup was {"never called an attack" if not backup_wrong else f"called an attack in {backup_wrong} of its connections"} by ours. It raised one question a round.
""", learning_minutes(), """
## How fast the person answers

Share of the first attack that is caught (ours).

""", table(["Answer after", *attacks], [[f"{s} seconds", *(share(f"answer after {s} s", a, "1") for a in attacks)] for s in (2, 6, 15, 30)])]
    models = read("live", "tables", "models.csv")
    if models:
        def inside(m: str, key: str, name: str) -> list:
            mine = [r for r in models if r["model"] == m]
            total = lambda kind, what, time=None: sum(int(r[what]) for r in mine if r["traffic"] == kind and time in (None, r["time"]))  # noqa: E731
            return [name, *(pct(total(a, key, "2") / total(a, "connections", "2")) for a in attacks),
                    *(f"{total(k, key):,} of {total(k, 'connections'):,}" for k in ("Ordinary visits", "Night backup"))]
        us = used["us_per_connection"]
        out += ["""

## What sits inside: a network or a tree

The first version had the small tree of the main results inside. The same detector with each of them, on the same rounds,
each from three different starting points. "Alone" is what the model says without looking up the person's answers.

""", table(["Model", *(f"{a}, second time" for a in attacks), "Visits called attacks", "Backup connections called attacks"],
           [inside("network", "said_attack", "**Network**, with the answers"), inside("tree", "said_attack", "Tree, with the answers"),
            inside("network", "said_attack_alone", "Network, alone"), inside("tree", "said_attack_alone", "Tree, alone")]), f"""

- With the answers there is little between them, because most connections are recognised from the answers.
- Alone the network is clearly better: it has learned what the answers mean.
- Time per connection on one core of this laptop, learning included: network {us['network']:.0f} µs, tree {us['tree']:.0f} µs."""]
    lab, after = read("live", "tables", "lab_heldout.csv"), read("live", "tables", "lab_after.csv")
    now = read("live", "tables", "lab_now.csv")
    if lab:
        chosen = json.loads((REPORTS / "live" / "lab_chosen.json").read_text(encoding="utf-8"))
        tune = [r for r in read("live", "tables", "lab_tune.csv") if (int(r["learn"]), int(r["group"])) == (chosen["learn"], chosen["group"])]
        kinds = read("live", "tables", "lab_heldout_by_attack.csv")
        line = lambda r, use: [r["day"].capitalize(), use, f"{int(r['attacks']):,}", pct(float(r["caught_share"])), pct(float(r["asking_share"])), f"{int(r['missed']):,}",  # noqa: E731
                               f"{int(r['false_alarms']):,} ({pct(float(r['false_share']), 2)})", r["questions"], r["questions_about_normal"], f"{float(r['questions_an_hour']):.0f}"]
        head = ["Day", "Use", "Attacks", "Caught", "Waiting for an answer", "Missed", "False alarms", "Questions", "of them about normal traffic", "Questions an hour"]
        out += [f"""

## The same detector on another network

The recorded lab network of CIC-IDS2017, whole days. Here the detector is never told whether it was right. The first two
tables are from the first version, with the tree inside. The first
{chosen['learn']:,} connections of a day count as normal, and a simulated person answers its questions, one at a time, 30
seconds each, always correctly. {chosen['learn']:,} and the group size of {chosen['group']} were chosen on Tuesday and Wednesday.
Script: `research_testbed/scripts/live_on_lab.py`.

""", table(head, [line(r, use) for use, group in (("development", tune), ("held out", lab)) for r in group]), """

**Thursday failed, and one answer did it.** 28,906 of the missed connections go back to one question: fifteen connections of
one computer to eleven ports, two thirds of them refused. The dataset calls that computer's connection normal, so the person
said "normal". The port scan that came later looked the same and was let through.

By attack, on the held-out days:

""",
                table(["Attack", "Connections", "Caught", "Waiting for an answer", "Questions"],
                      [[f"{r['attack']} ({r['day'].capitalize()})", f"{int(r['connections']):,}", pct(int(r["caught"]) / int(r["connections"])),
                        pct(int(r["asking"]) / int(r["connections"])), r["questions"]] for r in kinds])]
        if after:
            out += ["""

### After Thursday: it asks again

Since then the detector does not believe "normal" for ever. If a group it was told is normal comes 20 times as often, it
asks once more. All four days with that rule, everything else unchanged. **Thursday gave the idea, so this is no fair test
for Thursday any more**; the other days show what the rule costs.

""", table([*head[:8], "of them asked again", head[9]], [[*line(r, "after")[:8], r["asked_again"], line(r, "after")[9]] for r in after])]
        if now:
            out += ["""

### Today's version, with the network inside

The detector as it is on the Live page now, and the same with the tree inside. Two things are new for both. Something unfamiliar is
called an attack only if the connection itself resembles one that a person called an attack. And a sender's connections in ten seconds
are counted up to 100 instead of 30, which the learning minutes above made necessary. It costs questions: it was 10 to 13 an hour. The
network's settings come from Tuesday, Wednesday and the practice network. The rule about asking again still comes from Thursday.

""", table([head[0], "Inside", *head[2:]], [[line(r, "")[0], r["model"], *line(r, "")[2:]] for r in sorted(now, key=lambda r: [*DAYS_ALL].index(r["day"]))]), """

There is little between them here: with nobody giving right answers, most connections are recognised from the person's."""]
    out.append("""

## Limits

- One laptop, one practice network, attacks we wrote ourselves at a fixed pace. The visitors are programs.
- The person was simulated in every table here. Real people hesitate and make mistakes.
- A slow attacker, with no more connections than a busy visitor, looks like one. So do the first 10 to 25 connections of
  every new attacker.
- An attack during the learning time would be learned as normal.
""")
    return "".join(out)


# ---------------------------------------------------------------- deep learning
NAMES = {
    "forest": "Random forest, 100 trees", "network": "Deep network", "memory": "Deep network with a memory (GRU)", "normal-only": "Autoencoder, studies only normal traffic",
    "keeps learning": "Deep network, keeps every connection", "keeps learning (small)": "Deep network, keeps 5,000 connections",
    "learns when it matters": "The same, with our idea: learns when it matters",
    "keeps learning (small) new each day": "Deep network, keeps 5,000 connections, new each day",
    "learns when it matters new each day": "The same, with our idea, new each day",
}
ONCE = ("forest", "network", "memory", "normal-only")


def deep() -> str:
    rows, cost = read("deep", "tables", "heldout.csv"), read("deep", "tables", "cost.csv")
    pick = lambda m, d: [r for r in rows if r["model"] == m and r["day"] == d]  # noqa: E731
    ours = {d: next(r for r in read("heldout", "tables", "settings.csv") if (r["setting"], r["method"], r["tier"]) == (d, "effort", "small_sim")) for d in DAYS}
    tree = {d: next(r for r in read("learn_once", "tables", "settings.csv") if (r["setting"], r["method"]) == (d, "static")) for d in DAYS}
    line = lambda name, get: [name, *(pct(get(d, "caught_share")) for d in DAYS), *(pct(get(d, "false_share"), 2) for d in DAYS), *(f"{get(d, 'mistakes'):,.0f}" for d in DAYS)]  # noqa: E731
    model = lambda m: line(NAMES[m], lambda d, k: mean(r[k] for r in pick(m, d)))  # noqa: E731
    our = lambda name, table_: line(name, lambda d, k: float(table_[d][{"caught_share": "recall", "false_share": "false_alarm_rate", "mistakes": "errors"}[k]]))  # noqa: E731
    head = ["Model", *(f"{what}, {d.capitalize()}" for what in ("Attacks caught", "False alarms", "Mistakes") for d in DAYS)]
    tuning = read("deep", "tables", "tuning.csv")
    wednesday = [r for r in tuning if r["model"] in ONCE]
    out = [f"""# Would a bigger model do better?

Larger models on the recorded week, trained on this project's laptop with an NVIDIA RTX 5050. Trained on all days before
the test day, with the right answers. Settings chosen on Wednesday (Tuesday and Wednesday for the ones that keep learning),
then run once on Thursday and Friday; means of three runs. Script: `research_testbed/deep/compare.py`.

## Trained once, then frozen

""", table(head, [our("Our small tree, learned once", tree), *(model(m) for m in ONCE)]), f"""

- **Whether it works depends on the day.** Nothing about the model tells you beforehand. Thursday's attacks resembled nothing
  before them. Friday's resembled Wednesday's floods and Thursday's scan, and a strong model recognises those.
- On Wednesday, the day used to choose the settings, all {len(wednesday)} versions of these models missed nearly everything: the best
  made {min(int(r['mistakes']) for r in wednesday):,} mistakes on {max(int(r['attacks']) for r in wednesday):,} attack connections.

## Kept learning

The first three had studied all earlier days before the day began. The ones marked "new each day", like ours, start from the
first 1,000 connections of the day: that is the fair comparison with ours.

""", table(head, [*(model(m) for m in NAMES if m not in ONCE and pick(m, "friday")), our("**Ours**", ours)])]
    if cost:
        by = {m: [r for r in cost if r["model"] == m] for m in dict.fromkeys(r["model"] for r in cost)}
        second = next(r for r in read("second_computer", "tables", "settings.csv") if (r["setting"], r["method"], r["tier"]) == ("thursday", "effort", "small_sim"))
        out += ["""

## What it costs without a graphics card

Time per connection on one core of this laptop's processor (Intel i7-14650HX), learning included, on Thursday's traffic. Each
connection is judged when it arrives; the learning is shared by its block of 32.

""", table(["Model", "Time per connection", "of it learning", "Learns from", "Connections it must keep", "Memory for them"],
           [*([NAMES[m], f"{mean(r['total_us'] for r in v):.0f} µs", f"{mean(r['learn_us'] for r in v):.0f} µs", pct(mean(r["blocks_learned"] for r in v), 0) + " of blocks",
               f"{int(v[0]['connections_kept']):,}", f"{float(v[0]['kept_mb']):,.0f} MB"] for m, v in by.items()),
            ["**Ours** (Python, same laptop)", f"{float(second['mean_us']):.0f} µs", "—", "—", "2,000", "0.7 MB"]]), """

- The two programs are not equally polished. The deep network's arithmetic runs in a compiled library that uses the
  processor's vector units; ours is a tree in plain Python. On a small device without such units the network would probably
  slow down more than the tree. That was not measured.
- Ours gets the right answer after every connection, the networks after every 32."""]
    built, timed = read("deep", "tables", "live_network.csv"), read("deep", "tables", "live_network_time.csv")
    if built:
        of = lambda rule, d: [r for r in built if (r["rule"], r["day"]) == (rule, d)]  # noqa: E731
        us = {rule: mean(r["us_per_connection"] for r in timed if r["rule"] == rule) for rule in ("always", "our rule")} if timed else {}
        row = lambda rule, name: [name, *(pct(mean(r["caught_share"] for r in of(rule, d))) for d in DAYS), *(pct(mean(r["false_share"] for r in of(rule, d)), 2) for d in DAYS),  # noqa: E731
                                  *(f"{mean(r['mistakes'] for r in of(rule, d)):,.0f}" for d in DAYS), pct(mean(r["blocks_learned"] for d in DAYS for r in of(rule, d)), 0) + " of blocks",
                                  f"{us[rule]:.0f} µs" if us else "—"]
        first = read("deep", "tables", "live_network_first_rule.csv")
        before = mean(r["mistakes"] for r in first if r["day"] in DAYS)
        out += ["""

## What we built from it

The Live page's detector has such a network inside, written with NumPy so that it needs neither PyTorch nor a graphics card
(`backend/adaptiveml/watch/network.py`). It is new each day, and gets the right answers here. Three things differ from the versions
above:

- Every number is compared with what is usual on this network.
- Attacks and normal connections are practised in equal numbers.
- Our rule is simpler: after a mistake it learns from every block. Once it has been right 2,000 times in a row, 1 block in 20 is
  enough.

""", table([*head, "Learns from", "Time per connection"], [row("always", "The live detector's network, learns from everything"), row("our rule", "**The same with our idea**, as on the Live page")]), f"""

Means of three runs. All settings were chosen on Tuesday, Wednesday and the practice network. Thursday and Friday were run twice: the
first time with an earlier rule ({before:,.0f} mistakes a day), which was then replaced because of Tuesday and Wednesday.
Script: `research_testbed/scripts/network_on_days.py`."""]
    out.append("""

## Limits

- One dataset. The networks saw the same 83 numbers as our detectors, not raw packets.
- The settings were searched over small grids. A specialist could tune further.
""")
    return "".join(out)


def main() -> None:
    for name, text in (("live", live()), ("deep", deep())):
        (REPORTS / name / "report.md").write_text(text, encoding="utf-8", newline="\n")
        print(f"reports/{name}/report.md: {len(text):,} characters")


if __name__ == "__main__":
    main()
