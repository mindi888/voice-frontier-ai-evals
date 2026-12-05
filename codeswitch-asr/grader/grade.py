"""Grade one transcript of a mixed English/Mandarin recording.

Scores (all from code, no model judge):
  reward            share of critical spans found in the transcript (headline)
  mer               mixed error rate: errors / reference tokens, where each
                    Chinese character is one token and each English word is one
                    token (lower is better)
  switch_point_acc  share of language switches where the tokens on both sides
                    of the switch were transcribed correctly

In Valkyrie this runs as /tests/grade.py and reads /app/answer.txt and
/tests/gold.json. Locally, import grade() instead.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path

HAN = "㐀-䶿一-鿿豈-﫿"
TOKEN_RE = re.compile(rf"[{HAN}]|[a-z0-9]+(?:'[a-z]+)?")


def normalize(text: str) -> str:
    """Full-width to half-width, lowercase, curly quotes to straight."""
    text = unicodedata.normalize("NFKC", text).lower()
    return text.replace("’", "'").replace("‘", "'")


def compact(text: str) -> str:
    """Keep only letters, digits and Chinese characters: no spaces or punctuation."""
    return "".join(c for c in normalize(text) if c.isalnum())


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(normalize(text))


def lang(token: str) -> str:
    return "zh" if re.fullmatch(f"[{HAN}]", token) else "en"


def align(ref: list[str], hyp: list[str]) -> tuple[int, list[bool]]:
    """Edit distance, and for each reference token whether it was matched exactly."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
    matched = [False] * n
    i, j = n, m
    while i > 0 and j > 0:
        if ref[i - 1] == hyp[j - 1] and d[i][j] == d[i - 1][j - 1]:
            matched[i - 1] = True
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j - 1] + 1:
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return d[n][m], matched


def grade(hypothesis: str, gold: dict) -> dict:
    ref = tokens(gold["text"])
    hyp = tokens(hypothesis)
    hyp_compact = compact(hypothesis)

    spans = []
    for span in gold["critical_spans"]:
        options = [o.strip() for o in span.split("|") if o.strip()]
        found = any(compact(o) and compact(o) in hyp_compact for o in options)
        spans.append({"span": span, "found": found})
    span_acc = sum(s["found"] for s in spans) / len(spans) if spans else 0.0

    errors, matched = align(ref, hyp)
    mer = errors / len(ref) if ref else 0.0

    switches = [i for i in range(1, len(ref)) if lang(ref[i]) != lang(ref[i - 1])]
    switch_ok = [matched[i - 1] and matched[i] for i in switches]
    switch_acc = sum(switch_ok) / len(switch_ok) if switch_ok else 1.0

    missed_switches = [ref[i - 1] + "|" + ref[i] for i, ok in zip(switches, switch_ok) if not ok]
    return {
        "reward": round(span_acc, 4),
        "mer": round(mer, 4),
        "switch_point_acc": round(switch_acc, 4),
        "spans": spans,
        "missed_switches": missed_switches,
    }


def main() -> None:
    gold = json.loads(Path(os.environ.get("GOLD_FILE", "/tests/gold.json")).read_text(encoding="utf-8"))
    answer_file = Path(os.environ.get("ANSWER_FILE", "/app/answer.txt"))
    hypothesis = answer_file.read_text(encoding="utf-8") if answer_file.is_file() else ""
    result = grade(hypothesis, gold)

    out = Path(os.environ.get("VERIFIER_DIR", "/logs/verifier"))
    out.mkdir(parents=True, exist_ok=True)
    details = {
        "status": "success",
        "scores": {k: {"value": result[k]} for k in ("reward", "mer", "switch_point_acc")},
        "metadata": {
            "gold": gold["text"],
            "transcript": hypothesis[:2000],
            "spans": result["spans"],
            "missed_switches": result["missed_switches"],
        },
    }
    (out / "details.json").write_text(json.dumps(details, ensure_ascii=False))
    (out / "reward.json").write_text(json.dumps({"reward": result["reward"]}))


if __name__ == "__main__":
    main()
