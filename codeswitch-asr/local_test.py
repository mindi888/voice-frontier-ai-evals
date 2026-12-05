"""Transcribe the recordings in audio/ with ElevenLabs on this laptop and grade them.

A quick check before running on Valkyrie. Needs ELEVENLABS_API_KEY in the environment.
Run: python3 local_test.py                 (every recording)
     python3 local_test.py ent01          (only recordings whose name starts with ent01)
     python3 local_test.py --model scribe_v2 --language-code zh --secondary en
Results are saved to results/<model>.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "agent"))
sys.path.insert(0, str(ROOT / "grader"))
from build_tasks import AUDIO_EXTS, load_scripts  # noqa: E402
from grade import grade  # noqa: E402
from transcribe import transcribe  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("only", nargs="?", default="")
    parser.add_argument("--model", default="scribe_v3")
    parser.add_argument("--language-code", default="auto")
    parser.add_argument("--secondary", default="none")
    args = parser.parse_args()

    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("Set your key first:  read -s ELEVENLABS_API_KEY && export ELEVENLABS_API_KEY")

    scripts = load_scripts()
    recordings = sorted(p for p in (ROOT / "audio").iterdir()
                        if p.suffix.lower() in AUDIO_EXTS and p.name.startswith(args.only))
    results = []
    for audio in recordings:
        match = re.match(r"[a-z]+\d+", audio.stem.lower())
        if not match or match.group(0) not in scripts:
            print(f"skip {audio.name}: no matching id in scripts.csv")
            continue
        gold = scripts[match.group(0)]
        reply = transcribe(audio, args.model, key, args.language_code, args.secondary)
        text = (reply.get("text") or "").strip()
        score = grade(text, gold)
        results.append({"file": audio.name, "gold": gold["text"], "transcript": text, **score})
        missed = [s["span"] for s in score["spans"] if not s["found"]]
        print(f"\n{audio.name}  spans={score['reward']:.2f}  MER={score['mer']:.2f}  "
              f"switch={score['switch_point_acc']:.2f}")
        print(f"  said:  {gold['text']}\n  heard: {text}")
        if missed:
            print(f"  missed: {', '.join(missed)}")

    if results:
        n = len(results)
        print(f"\n{args.model} on {n} recording(s): "
              f"critical spans {sum(r['reward'] for r in results) / n:.1%}, "
              f"MER {sum(r['mer'] for r in results) / n:.1%}, "
              f"switch points {sum(r['switch_point_acc'] for r in results) / n:.1%}")
        out = ROOT / "results"
        out.mkdir(exist_ok=True)
        (out / f"{args.model}.json").write_text(json.dumps(results, ensure_ascii=False, indent=2),
                                                encoding="utf-8")


if __name__ == "__main__":
    main()
