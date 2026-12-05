"""Score 1 if the saved answer is exactly 391, otherwise 0."""
import json
from pathlib import Path

answer_file = Path("/app/answer.txt")
answer = answer_file.read_text().strip() if answer_file.is_file() else ""
score = 1.0 if answer == "391" else 0.0

out = Path("/logs/verifier")
out.mkdir(parents=True, exist_ok=True)
(out / "details.json").write_text(json.dumps(
    {"status": "success", "scores": {"reward": {"value": score}}, "metadata": {"answer": answer[:500]}}))
(out / "reward.json").write_text(json.dumps({"reward": score}))
