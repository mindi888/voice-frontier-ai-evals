"""Download finished Valkyrie runs and compare them task by task.

Run: python3 compare_runs.py [--name NAME] LABEL=RUN_ID [LABEL=RUN_ID ...]
Writes results/comparison.md and results/<label>.json, and prints a summary.
With --name, writes results/NAME.md and results/NAME/<label>.json instead.
Scores are recomputed from each saved transcript with grader/grade.py.
"""
from __future__ import annotations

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


def main() -> None:
    args = sys.argv[1:]
    name = ""
    if args[:1] == ["--name"] and len(args) > 1:
        name, args = args[1], args[2:]
    runs = [a.split("=", 1) for a in args]
    if not runs:
        sys.exit(__doc__)
    scripts = load_scripts()
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    scores = out / name if name else out
    scores.mkdir(exist_ok=True)

    table = {}
    for label, run_id in runs:
        folder = out / "downloads" / label
        if not folder.exists():
            subprocess.run(["valk", "run", "download", run_id, "--output", str(folder)],
                           check=True, capture_output=True)
        rows = {}
        for sid in scripts:
            for task_dir in sorted(folder.glob(f"{sid}*")):
                answer = task_dir / "agent_output" / "logs" / "agent" / "answer.txt"
                text = answer.read_text(encoding="utf-8").strip() if answer.is_file() else ""
                rows[task_dir.name] = {"transcript": text, "ran": answer.is_file(),
                                       **grade(text, scripts[sid])}
        table[label] = rows
        (scores / f"{label}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    labels = [l for l, _ in runs]
    tasks = sorted({t for rows in table.values() for t in rows})
    lines = ["# Code-switching ASR results", "",
             "| Setting | Tasks run | Critical spans | MER (lower is better) | Switch points |",
             "|---|---|---|---|---|"]
    for label in labels:
        rows = [r for r in table[label].values() if r["ran"]]
        n = len(rows) or 1
        lines.append(f"| {label} | {len(rows)}/{len(table[label])} | "
                     f"{sum(r['reward'] for r in rows) / n:.1%} | {sum(r['mer'] for r in rows) / n:.1%} | "
                     f"{sum(r['switch_point_acc'] for r in rows) / n:.1%} |")

    lines += ["", "## By category (critical spans)", "",
              "| Category | " + " | ".join(labels) + " |", "|---" * (len(labels) + 1) + "|"]
    by_cat = defaultdict(lambda: defaultdict(list))
    for label in labels:
        for task, r in table[label].items():
            if r["ran"]:
                by_cat[scripts[task.split("-")[0]]["category"]][label].append(r["reward"])
    for cat, vals in by_cat.items():
        lines.append(f"| {cat} | " + " | ".join(
            f"{sum(vals[l]) / len(vals[l]):.0%}" if vals[l] else "-" for l in labels) + " |")

    lines += ["", "## Missed critical spans", ""]
    for task in tasks:
        sid = task.split("-")[0]
        misses = []
        for label in labels:
            r = table[label].get(task)
            if r and any(not s["found"] for s in r["spans"]):
                missed = ", ".join(s["span"].split("|")[0] for s in r["spans"] if not s["found"])
                misses.append(f"- **{label}** missed {missed}: `{r['transcript']}`")
        if misses:
            lines += [f"**{task}**: {scripts[sid]['text']}", ""] + misses + [""]

    report = "\n".join(lines) + "\n"
    (out / f"{name or 'comparison'}.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
