"""Human check of the automatic TTS grader.

1) python3 labels.py make v3=RUN_ID v2=RUN_ID
   Downloads the runs and writes labels/sheet.csv with 30 clips in random order.
   Listen to each clip and put y (every key word said correctly, in the right
   language) or n in the "human" column. Don't open key.json or the scores first.
2) python3 labels.py score
   Compares your labels with the automatic grader: agreement and Cohen's kappa.
"""
from __future__ import annotations

import csv
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "codeswitch-asr" / "grader"))
sys.path.insert(0, str(ROOT / "grader"))
from grade_tts import grade_tts  # noqa: E402

OUT = ROOT / "labels"


def make(runs: list[str]) -> None:
    if (OUT / "sheet.csv").exists():
        sys.exit("labels/sheet.csv already exists; move it first so labels aren't lost")
    clips = []
    for arg in runs:
        label, run_id = arg.split("=", 1)
        folder = ROOT / "results" / label
        if not folder.exists():
            subprocess.run(["valk", "run", "download", run_id, "--output", str(folder)], check=True)
        for audio in sorted(folder.glob("*/agent_output/logs/agent/speech.mp3")):
            saved = json.loads((audio.parent / "answer.txt").read_text(encoding="utf-8"))
            sid = audio.parts[-5]
            gold = json.loads((ROOT / "tasks" / sid / "tests" / "gold.json").read_text(encoding="utf-8"))
            clips.append((audio, label, sid, gold, grade_tts(saved["listeners"], gold)["reward"] == 1))
    random.Random(0).shuffle(clips)
    (OUT / "audio").mkdir(parents=True, exist_ok=True)
    key = {}
    with open(OUT / "sheet.csv", "w", encoding="utf-8-sig", newline="") as f:
        sheet = csv.writer(f)
        sheet.writerow(["clip", "sentence", "key_words", "human"])
        for n, (audio, label, sid, gold, auto) in enumerate(clips[:30], start=1):
            name = f"clip{n:02}.mp3"  # hides which voice model made it
            shutil.copy(audio, OUT / "audio" / name)
            sheet.writerow([name, gold["text"], "; ".join(gold["critical_spans"]), ""])
            key[name] = {"run": label, "id": sid, "auto": auto}
    (OUT / "key.json").write_text(json.dumps(key, indent=2))
    print(f"{len(key)} clips in {OUT / 'audio'}; fill in {OUT / 'sheet.csv'}")


def score() -> None:
    key = json.loads((OUT / "key.json").read_text())
    with open(OUT / "sheet.csv", encoding="utf-8-sig", newline="") as f:
        pairs = [(r["human"].strip().lower() == "y", key[r["clip"]]["auto"])
                 for r in csv.DictReader(f) if r["human"].strip().lower() in ("y", "n")]
    if not pairs:
        sys.exit("No y/n labels yet")
    n = len(pairs)
    agree = sum(h == a for h, a in pairs) / n
    human, auto = sum(h for h, _ in pairs) / n, sum(a for _, a in pairs) / n
    chance = human * auto + (1 - human) * (1 - auto)
    kappa = "undefined (every label is the same)" if chance == 1 else f"{(agree - chance) / (1 - chance):.2f}"
    print(f"{n} clips: agreement {agree:.0%}, Cohen's kappa {kappa}")
    print(f"passed by human {human:.0%}, by grader {auto:.0%}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"] and sys.argv[2:]:
        make(sys.argv[2:])
    elif sys.argv[1:] == ["score"]:
        score()
    else:
        sys.exit(__doc__)
