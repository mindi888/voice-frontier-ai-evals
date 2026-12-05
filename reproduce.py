"""Re-grade every saved transcript and the human check. No API keys needed.

Run from the repo root: python3 reproduce.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ASR, TTS = ROOT / "codeswitch-asr", ROOT / "codeswitch-tts"
sys.path[:0] = [str(ASR), str(ASR / "grader"), str(TTS / "grader")]
from build_tasks import load_scripts  # noqa: E402
from grade import grade  # noqa: E402
from grade_tts import grade_tts  # noqa: E402


def mean(rows, key):
    return 100 * sum(r[key] for r in rows) / len(rows)


scripts = load_scripts()
print("Test 1: speech to text (30 recordings)")
print(f"{'setting':22}{'critical':>10}{'MER':>8}{'switch':>8}")
for label in ("v3-zh-en", "v3-auto", "v2-auto", "inkling-simplified", "muse", "sensevoice", "inkling"):
    saved = json.loads((ASR / "results" / f"{label}.json").read_text(encoding="utf-8"))
    rows = [grade(r["transcript"], scripts[task.split("-")[0]]) for task, r in saved.items() if r["ran"]]
    name = "inkling (first prompt)" if label == "inkling" else label
    print(f"{name:22}{mean(rows, 'reward'):9.1f}%{mean(rows, 'mer'):7.1f}%{mean(rows, 'switch_point_acc'):7.1f}%")

print("\nTest 2: text to speech (24 clips per voice model)")
print(f"{'voice model':26}{'panel':>8}{'scribe':>8}{'muse':>8}{'sensevoice':>12}")
for model in ("eleven_v3", "eleven_multilingual_v2"):
    saved = json.loads((TTS / f"results_{model}.json").read_text(encoding="utf-8"))
    rows = [grade_tts(r["transcripts"], scripts[sid]) for sid, r in saved.items()]
    print(f"{model:26}" + "".join(f"{mean(rows, k):7.1f}%" for k in ("reward", "scribe", "muse"))
          + f"{mean(rows, 'sensevoice'):11.1f}%")

key = json.loads((TTS / "labels" / "key.json").read_text(encoding="utf-8"))
with open(TTS / "labels" / "sheet.csv", encoding="utf-8-sig", newline="") as f:
    pairs = [(r["human"].strip().lower() == "y", key[r["clip"]]["auto"]) for r in csv.DictReader(f)]
n = len(pairs)
agree = sum(h == a for h, a in pairs) / n
human, auto = sum(h for h, _ in pairs) / n, sum(a for _, a in pairs) / n
chance = human * auto + (1 - human) * (1 - auto)
print(f"\nHuman check: {n} clips, agreement {agree:.0%}, Cohen's kappa {(agree - chance) / (1 - chance):.2f}")
