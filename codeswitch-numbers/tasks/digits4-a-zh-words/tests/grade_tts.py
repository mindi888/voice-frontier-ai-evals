"""A critical span passes if at least 2 of the 3 listeners caught it in the TTS audio."""
from __future__ import annotations

import json
import os
from pathlib import Path

from grade import grade  # the transcription grader

LISTENERS = ("scribe", "muse", "sensevoice")


def grade_tts(transcripts: dict, gold: dict) -> dict:
    results = {name: grade(transcripts.get(name, ""), gold) for name in LISTENERS}
    spans = []
    for i, first in enumerate(results["scribe"]["spans"]):
        heard = [name for name in LISTENERS if results[name]["spans"][i]["found"]]
        spans.append({"span": first["span"], "heard_by": heard, "found": len(heard) >= 2})
    return {"reward": round(sum(s["found"] for s in spans) / len(spans), 4), "spans": spans,
            **{name: results[name]["reward"] for name in LISTENERS}}


def main() -> None:
    gold = json.loads(Path(os.environ.get("GOLD_FILE", "/tests/gold.json")).read_text(encoding="utf-8"))
    answer = Path(os.environ.get("ANSWER_FILE", "/app/answer.txt"))
    saved = json.loads(answer.read_text(encoding="utf-8")) if answer.is_file() else {}
    transcripts = saved.get("listeners", {})
    result = grade_tts(transcripts, gold)
    out = Path(os.environ.get("VERIFIER_DIR", "/logs/verifier"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "details.json").write_text(json.dumps({
        "status": "success" if transcripts else "error",
        "scores": {k: {"value": result[k]} for k in ("reward", *LISTENERS)},
        "metadata": {"gold": gold["text"], "transcripts": transcripts, "spans": result["spans"]},
    }, ensure_ascii=False))
    (out / "reward.json").write_text(json.dumps({"reward": result["reward"]}))


if __name__ == "__main__":
    main()
