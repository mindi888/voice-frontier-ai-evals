"""Build the text-to-speech dataset in tasks/ and copy the listeners into agent/.

Only sentences whose critical spans at least 2 of the 3 listeners all caught on the
HUMAN recording are used, so a voice isn't blamed for what the listeners can't hear.
Run: python3 build_tasks.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ASR = ROOT.parent / "codeswitch-asr"
sys.path.insert(0, str(ASR))
from build_tasks import IMAGE, METRIC, load_scripts  # noqa: E402

PANEL = {"v3-auto": "scribe", "muse": "muse", "sensevoice": "sensevoice"}
TASK_TOML = """schema_version = "1.3"
artifacts = ["/app/answer.txt"]

[task]
name = "codeswitch/tts-{sid}"

[metadata.valkyrie]
verifier_result_file = "details.json"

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


def reliable(scripts: dict) -> list[str]:
    runs = [json.loads((ASR / "results" / f"{label}.json").read_text(encoding="utf-8")) for label in PANEL]
    return [sid for sid, s in scripts.items()
            if all(sum(r[sid]["spans"][i]["found"] for r in runs) >= 2 for i in range(len(s["critical_spans"])))]


def main() -> None:
    scripts = load_scripts()
    chosen = reliable(scripts)
    tasks = ROOT / "tasks"
    shutil.rmtree(tasks, ignore_errors=True)
    for sid in chosen:
        folder = tasks / sid
        (folder / "environment").mkdir(parents=True)
        (folder / "tests").mkdir()
        (folder / "environment" / "Dockerfile").write_text(f"FROM {IMAGE}\nWORKDIR /app\n")
        # the instruction is exactly the sentence the voice reads
        (folder / "instruction.md").write_text(scripts[sid]["text"] + "\n", encoding="utf-8")
        (folder / "task.toml").write_text(TASK_TOML.format(sid=sid), encoding="utf-8")
        (folder / "tests" / "gold.json").write_text(
            json.dumps({"id": sid, **scripts[sid]}, ensure_ascii=False, indent=2), encoding="utf-8")
        shutil.copy(ASR / "grader" / "grade.py", folder / "tests" / "grade.py")
        shutil.copy(ROOT / "grader" / "grade_tts.py", folder / "tests" / "grade_tts.py")
        (folder / "tests" / "test.sh").write_text("#!/bin/sh\nset -eu\nexec python3 /tests/grade_tts.py\n")
        (folder / "tests" / "test.sh").chmod(0o755)
        (folder / "tests" / "Dockerfile").write_text(f"FROM {IMAGE}\nCOPY . /tests/\n")
    (tasks / "harbor.yaml").write_text(
        "datasets:\n  - path: .\nmetrics:\n  - type: uv-script\n    kwargs:\n      script_path: metric.py\n")
    (tasks / "metric.py").write_text(METRIC)
    (tasks / "score_types.json").write_text(json.dumps(
        {k: {"unit": "fraction"} for k in ("reward", "scribe", "muse", "sensevoice")}, indent=2))
    shutil.copy(ASR / "agent" / "transcribe.py", ROOT / "agent" / "asr_listeners.py")
    shutil.copy(ASR / "muse-agent" / "transcribe.py", ROOT / "agent" / "muse_listener.py")
    print(f"Built {len(chosen)} task(s). Left out: {', '.join(s for s in scripts if s not in chosen)}")


if __name__ == "__main__":
    main()
