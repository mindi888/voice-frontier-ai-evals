"""Turn scripts.csv + the recordings in audio/ into a Valkyrie dataset in tasks/.

Name each recording after its script id, optionally followed by the speaker:
    audio/alt01.m4a          one task:  alt01
    audio/alt01_summer.m4a   one task:  alt01-summer
Run: python3 build_tasks.py   (tasks/ is rebuilt from scratch every time)
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
TASKS = ROOT / "tasks"
AUDIO_EXTS = {".m4a", ".mp4", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".webm", ".flac", ".aiff", ".mov", ".caf"}
BENCHMARK = "codeswitch"
IMAGE = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"

TASK_TOML = """schema_version = "1.3"
artifacts = ["/app/answer.txt"]

[task]
name = "{benchmark}/{task}"

[metadata.valkyrie]
verifier_result_file = "details.json"

[metadata.codeswitch]
script_id = "{script_id}"
speaker = "{speaker}"
category = "{category}"

[agent]
timeout_sec = 600.0

[environment]

[verifier]
environment_mode = "separate"
timeout_sec = 120.0

[verifier.environment]
cpus = 1.0
memory_mb = 1024
storage_mb = 1024
"""

INSTRUCTION = """Transcribe the recording at /app/audio{ext} exactly as spoken.
The speaker mixes English and Mandarin Chinese. Write each word in the language and
script it was spoken in: do not translate. Save only the transcript to /app/answer.txt.
"""

METRIC = '''# /// script
# requires-python = ">=3.10"
# ///
"""Dataset score: the average critical-span accuracy across tasks."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("-i", "--input-path", required=True)
parser.add_argument("-o", "--output-path", required=True)
args = parser.parse_args()

rows = [json.loads(line) for line in Path(args.input_path).read_text().splitlines() if line.strip()]
total = sum((row or {}).get("reward", 0) for row in rows)
Path(args.output_path).write_text(json.dumps({"reward": total / len(rows) if rows else 0}))
'''


def load_scripts() -> dict:
    with open(ROOT / "scripts.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    nouns = json.loads((ROOT / "pinyin_nouns.json").read_text(encoding="utf-8"))
    scripts = {}
    for row in rows:
        sid = row["id"].strip()
        spans = [s.strip() for s in row["critical_spans"].split(";") if s.strip()]
        if not spans:
            sys.exit(f"{sid}: needs at least one critical span")
        sys.path.insert(0, str(ROOT / "grader"))
        from grade import compact
        for span in spans:
            if not any(compact(o) and compact(o) in compact(row["text"]) for o in span.split("|")):
                sys.exit(f"{sid}: critical span '{span}' isn't in the sentence; fix scripts.csv")
        scripts[sid] = {"text": row["text"].strip(), "critical_spans": spans,
                        "category": row.get("category", "").strip(),
                        "pinyin_nouns": nouns.get(sid, {})}
        for noun in scripts[sid]["pinyin_nouns"]:
            if noun not in row["text"]:
                sys.exit(f"{sid}: pinyin noun '{noun}' isn't in the sentence")
    return scripts


def main() -> None:
    scripts = load_scripts()
    recordings = sorted(p for p in (ROOT / "audio").iterdir() if p.suffix.lower() in AUDIO_EXTS)
    if TASKS.exists():
        shutil.rmtree(TASKS)
    TASKS.mkdir()

    built, unknown = [], []
    for audio in recordings:
        match = re.fullmatch(r"([a-z]+\d+)(?:_([A-Za-z]\w*))?", audio.stem.lower())
        if not match or match.group(1) not in scripts:
            unknown.append(audio.name)
            continue
        sid, speaker = match.group(1), (match.group(2) or "").lower()
        task = f"{sid}-{speaker}" if speaker else sid
        script = scripts[sid]
        ext = audio.suffix.lower()

        folder = TASKS / task
        (folder / "environment").mkdir(parents=True)
        (folder / "tests").mkdir()
        shutil.copy(audio, folder / "environment" / f"audio{ext}")
        (folder / "environment" / "Dockerfile").write_text(
            f"FROM {IMAGE}\nWORKDIR /app\nCOPY audio{ext} /app/audio{ext}\n")
        (folder / "instruction.md").write_text(INSTRUCTION.format(ext=ext), encoding="utf-8")
        (folder / "task.toml").write_text(TASK_TOML.format(
            benchmark=BENCHMARK, task=task, script_id=sid, speaker=speaker,
            category=script["category"]), encoding="utf-8")
        (folder / "tests" / "gold.json").write_text(
            json.dumps({"id": sid, **script}, ensure_ascii=False, indent=2), encoding="utf-8")
        shutil.copy(ROOT / "grader" / "grade.py", folder / "tests" / "grade.py")
        (folder / "tests" / "test.sh").write_text("#!/bin/sh\nset -eu\nexec python3 /tests/grade.py\n")
        (folder / "tests" / "test.sh").chmod(0o755)
        (folder / "tests" / "Dockerfile").write_text(f"FROM {IMAGE}\nCOPY . /tests/\n")
        built.append(task)

    (TASKS / "harbor.yaml").write_text(
        "datasets:\n  - path: .\nmetrics:\n  - type: uv-script\n    kwargs:\n      script_path: metric.py\n")
    (TASKS / "metric.py").write_text(METRIC)
    (TASKS / "score_types.json").write_text(json.dumps(
        {"reward": {"unit": "fraction"}, "mer": {"unit": "fraction"},
         "switch_point_acc": {"unit": "fraction"}}, indent=2))

    recorded = {t.split("-")[0] for t in built}
    print(f"Built {len(built)} task(s) in {TASKS}")
    if unknown:
        print("Skipped (name doesn't match an id in scripts.csv):", ", ".join(unknown))
    missing = [s for s in scripts if s not in recorded]
    if missing:
        print(f"No recording yet for {len(missing)} script(s): {', '.join(missing)}")


if __name__ == "__main__":
    main()
