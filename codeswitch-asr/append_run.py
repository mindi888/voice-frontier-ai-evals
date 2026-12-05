"""Add one finished Valkyrie run to results/comparison.md without rewriting it.

Run: python3 append_run.py LABEL RUN_ID ["Section title"] [--doc results/comparison.md]

Downloads the run (once) to results/downloads/LABEL, re-grades every transcript with
grader/grade.py, saves results/LABEL.json like compare_runs.py does, and appends a
section in the same style as the existing doc: summary row (with the settings already
in results/*.json for reference), critical spans by category and by speaker, and the
spans this run missed. Everything already in the doc is left exactly as it was.
"""
from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "grader"))
sys.path.insert(0, str(ROOT))
from build_tasks import load_scripts  # noqa: E402
from grade import grade  # noqa: E402

# Who read each recording (from the team, Dec 5).
SPEAKERS = {
    "alt01": "Mindi", "alt02": "Summer", "alt03": "Mindi", "alt04": "Cynthia", "alt05": "Mindi",
    "ent01": "Summer", "ent02": "Mindi", "ent03": "Mindi", "ent04": "Mindi", "ent05": "Mindi",
    "num01": "Cynthia", "num02": "Cynthia", "num03": "Summer", "num04": "Cynthia", "num05": "Summer",
    "hom01": "Cynthia", "hom02": "Cynthia", "hom03": "Cynthia", "hom04": "Cynthia", "hom05": "Cynthia",
    "loan01": "Summer", "loan02": "Summer", "loan03": "Summer", "loan04": "Summer", "loan05": "Summer",
    "poly01": "Summer", "poly02": "Summer", "poly03": "Summer", "poly04": "Summer", "poly05": "Summer",
}


def grade_run(label: str, run_id: str, scripts: dict) -> dict:
    folder = ROOT / "results" / "downloads" / label
    if not folder.exists():
        subprocess.run(["valk", "run", "download", run_id, "--output", str(folder)],
                       check=True, capture_output=True)
    rows = {}
    for sid in scripts:
        for task_dir in sorted(folder.glob(f"{sid}*")):
            answer = task_dir / "agent_output" / "logs" / "agent" / "answer.txt"
            text = answer.read_text(encoding="utf-8").strip() if answer.is_file() else ""
            rows[task_dir.name] = {"transcript": text, "ran": answer.is_file(), **grade(text, scripts[sid])}
    for sid in scripts:  # a task with no folder at all still counts, as not run
        rows.setdefault(sid, {"transcript": "", "ran": False, **grade("", scripts[sid])})
    (ROOT / "results" / f"{label}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return rows


def summary(rows: dict) -> tuple[int, int, float, float, float]:
    ran = [r for r in rows.values() if r["ran"]]
    n = len(ran) or 1
    return (len(ran), len(rows), sum(r["reward"] for r in ran) / n,
            sum(r["mer"] for r in ran) / n, sum(r["switch_point_acc"] for r in ran) / n)


def section(label: str, run_id: str, title: str, rows: dict, scripts: dict) -> str:
    others = {}
    for path in sorted((ROOT / "results").glob("*.json")):
        if path.stem != label:
            others[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    labels = [label] + list(others)
    table = {label: rows, **others}

    lines = [f"## {title}", "",
             f"Run `{run_id}`, added {datetime.date.today().isoformat()}. "
             "Other settings are shown for reference, re-graded from their saved transcripts.", "",
             "| Setting | Tasks run | Critical spans | MER (lower is better) | Switch points |",
             "|---|---|---|---|---|"]
    for l in labels:
        ran, total, span, mer, sw = summary(table[l])
        name = f"**{l}**" if l == label else l
        lines.append(f"| {name} | {ran}/{total} | {span:.1%} | {mer:.1%} | {sw:.1%} |")

    def breakdown(heading: str, key) -> None:
        nonlocal lines
        lines += ["", f"### {title}: by {heading} (critical spans)", "",
                  f"| {heading.capitalize()} | " + " | ".join(labels) + " |", "|---" * (len(labels) + 1) + "|"]
        groups = defaultdict(lambda: defaultdict(list))
        for l in labels:
            for task, r in table[l].items():
                if r["ran"]:
                    groups[key(task)][l].append(r["reward"])
        for g, vals in groups.items():
            lines.append(f"| {g} | " + " | ".join(
                f"{sum(vals[l]) / len(vals[l]):.0%}" if vals[l] else "-" for l in labels) + " |")

    breakdown("category", lambda t: scripts[t.split("-")[0]]["category"])
    breakdown("speaker", lambda t: SPEAKERS.get(t.split("-")[0], "unknown"))

    lines += ["", f"### {title}: missed critical spans", ""]
    for task in sorted(rows):
        r = rows[task]
        sid = task.split("-")[0]
        if not r["ran"]:
            lines += [f"**{task}**: {scripts[sid]['text']}", "", f"- **{label}** did not finish this task", ""]
        elif any(not s["found"] for s in r["spans"]):
            missed = ", ".join(s["span"].split("|")[0] for s in r["spans"] if not s["found"])
            lines += [f"**{task}**: {scripts[sid]['text']}", "",
                      f"- **{label}** missed {missed}: `{r['transcript']}`", ""]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("run_id")
    parser.add_argument("title", nargs="?")
    parser.add_argument("--doc", default=str(ROOT / "results" / "comparison.md"))
    args = parser.parse_args()

    scripts = load_scripts()
    rows = grade_run(args.label, args.run_id, scripts)
    text = section(args.label, args.run_id, args.title or args.label, rows, scripts)
    doc = Path(args.doc)
    before = doc.read_text(encoding="utf-8") if doc.exists() else ""
    doc.write_text(before.rstrip("\n") + "\n\n" + text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
