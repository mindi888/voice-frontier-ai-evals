"""Build the number test's Valkyrie dataset in tasks/ from numbers.csv.

Same setup as codeswitch-tts: the agent (tts-agent) reads the sentence with an ElevenLabs
voice, three listeners transcribe it, and a number passes if at least 2 of the 3 heard it.
Run: python3 sentences.py && python3 build_tasks.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ASR = ROOT.parent / "codeswitch-asr"
TTS = ROOT.parent / "codeswitch-tts"
sys.path.insert(0, str(ASR))
from build_tasks import IMAGE, METRIC  # noqa: E402  (codeswitch-asr)
from sentences import load_sentences  # noqa: E402

TASK_TOML = """schema_version = "1.3"
artifacts = ["/app/answer.txt"]

[task]
name = "codeswitch/tts-num-{id}"

[metadata.valkyrie]
verifier_result_file = "details.json"

[metadata.codeswitch]
type = "{type}"
item = "{item}"
frame = "{frame}"
form = "{form}"

[agent]
timeout_sec = 900.0

[environment]

[verifier]
environment_mode = "separate"
timeout_sec = 120.0

[verifier.environment]
cpus = 1.0
memory_mb = 1024
storage_mb = 1024
"""


def main() -> None:
    sentences = load_sentences()
    tasks = ROOT / "tasks"
    shutil.rmtree(tasks, ignore_errors=True)
    for sid, s in sentences.items():
        folder = tasks / sid
        (folder / "environment").mkdir(parents=True)
        (folder / "tests").mkdir()
        (folder / "environment" / "Dockerfile").write_text(f"FROM {IMAGE}\nWORKDIR /app\n")
        # the instruction is exactly the sentence the voice reads
        (folder / "instruction.md").write_text(s["text"] + "\n", encoding="utf-8")
        (folder / "task.toml").write_text(TASK_TOML.format(**s), encoding="utf-8")
        (folder / "tests" / "gold.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
        shutil.copy(ASR / "grader" / "grade.py", folder / "tests" / "grade.py")
        shutil.copy(TTS / "grader" / "grade_tts.py", folder / "tests" / "grade_tts.py")
        (folder / "tests" / "test.sh").write_text("#!/bin/sh\nset -eu\nexec python3 /tests/grade_tts.py\n")
        (folder / "tests" / "test.sh").chmod(0o755)
        (folder / "tests" / "Dockerfile").write_text(f"FROM {IMAGE}\nCOPY . /tests/\n")
    (tasks / "harbor.yaml").write_text(
        "datasets:\n  - path: .\nmetrics:\n  - type: uv-script\n    kwargs:\n      script_path: metric.py\n")
    (tasks / "metric.py").write_text(METRIC)
    (tasks / "score_types.json").write_text(json.dumps(
        {k: {"unit": "fraction"} for k in ("reward", "scribe", "muse", "sensevoice")}, indent=2))
    print(f"Built {len(sentences)} task(s) in {tasks.relative_to(ROOT.parent)}")


if __name__ == "__main__":
    main()
