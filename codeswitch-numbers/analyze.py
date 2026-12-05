"""Analyze the number test: where do voices get numbers wrong?

1) python3 analyze.py report v3=RUN_ID v2=RUN_ID flash=RUN_ID
   Downloads the runs (once) to results/<label>/ and writes results/report.md and
   results/<label>.json.
2) python3 analyze.py labels-make [N]
   Blind human check: copies N random clips (default 30) to labels/audio/ and writes
   labels/sheet.csv. Listen, put y (every number said correctly) or n in "human".
   Don't open labels/key.json first.
3) python3 analyze.py labels-score
   Agreement and Cohen's kappa between your labels and the automatic grader.

A number passes if at least 2 of the 3 listeners (Scribe v3, Muse, SenseVoice) wrote its
value, in either language. "Digit errors" is a softer score: for each listener, the fewest
character edits that turn the number into some stretch of the transcript, divided by the
number's length; the median over the three listeners is reported.
"""
from __future__ import annotations

import csv
import json
import random
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
import re
from statistics import median

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "codeswitch-asr" / "grader"))
sys.path.insert(0, str(ROOT.parent / "codeswitch-tts" / "grader"))
from grade import tokens  # noqa: E402
from grade_tts import LISTENERS, grade_tts  # noqa: E402
from sentences import FRAMES, TYPES, load_sentences  # noqa: E402

RESULTS = ROOT / "results"
REFUSAL = re.compile(r"(can't|cannot|unable|no audio|don't have access|redact|隐去|无法|敏感)", re.I)
LABELS = ROOT / "labels"
FRAME_NAMES = {"en": "English only", "zh": "Chinese only", "mixzh": "Chinese + English words",
               "mixen": "English + Chinese words"}


def closest_edit(target: str, text: str) -> int:
    """Fewest edits turning target into any substring of text (Sellers' algorithm)."""
    prev = [0] * (len(text) + 1)
    for i, t in enumerate(target, 1):
        cur = [i] + [0] * len(text)
        for j, c in enumerate(text, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (t != c))
        prev = cur
    return min(prev)


def digit_error(span: str, transcript: str) -> float:
    target = "".join(tokens(span))
    return closest_edit(target, "".join(tokens(transcript))) / len(target)


# ---------- load and grade ----------

def download(label: str, run_id: str) -> Path:
    folder = RESULTS / label
    if not folder.exists():
        subprocess.run(["valk", "run", "download", run_id, "--output", str(folder)],
                       check=True, capture_output=True)
    return folder


def load_run(label: str, folder: Path, sentences: dict) -> dict:
    clips = {}
    for sid, s in sentences.items():
        answer = folder / sid / "agent_output" / "logs" / "agent" / "answer.txt"
        if not answer.is_file():
            clips[sid] = {"ran": False}
            continue
        saved = json.loads(answer.read_text(encoding="utf-8"))
        heard = saved["listeners"]
        result = grade_tts(heard, s)
        for span in result["spans"]:
            span["digit_error"] = round(median(digit_error(span["span"], heard.get(n, "")) for n in LISTENERS), 4)
        clips[sid] = {"ran": True, "model": saved["model"], "text": s["text"], "transcripts": heard,
                      "audio": str(answer.parent / "speech.mp3"), **result}
    return clips


# ---------- tables ----------

def cell(passed: int, total: int) -> str:
    return f"{passed / total:.0%} ({passed}/{total})" if total else "-"


def spans_of(runs: dict, sentences: dict, **where) -> list[dict]:
    """Every number (span) in the runs whose sentence matches where (type=..., frame=..., ...)."""
    out = []
    for label, clips in runs.items():
        for sid, c in clips.items():
            s = sentences[sid]
            if c["ran"] and all((s.get(k) if k != "label" else label) in (v if isinstance(v, (list, tuple, set)) else [v])
                                for k, v in where.items()):
                out += [{**span, "label": label, "sid": sid, **{k: s[k] for k in ("type", "frame", "form", "item")},
                         "transcripts": c["transcripts"], "text": c["text"]} for span in c["spans"]]
    return out


def rate(spans: list[dict], key=lambda s: s["found"]) -> str:
    return cell(sum(bool(key(s)) for s in spans), len(spans))


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(r) + " |" for r in rows]


def report(runs: dict, sentences: dict, run_ids: dict) -> str:
    labels = list(runs)
    L = ["# Test 3: can voices read numbers? Where exactly do they fail?", "",
         "Each voice model (ElevenLabs, voice `EXAVITQu4vr4xnSDxMaL`, same as Test 2) read 84 sentences "
         "built from a factor table (`numbers.csv`, made by `sentences.py`): 7 kinds of number x 4 language "
         "frames x 2 different numbers, plus a spelled-out copy of the first number of each kind. "
         "Three listeners (Scribe v3, Muse Spark Open, SenseVoice Small) transcribed each clip. A number "
         "**passes** if at least 2 of 3 wrote its value, in either language (8315 = eight three one five = "
         "八三一五). Percentages are share of numbers that passed, with counts.", "",
         "Frames: **en** English only, **zh** Chinese only (the two controls), **mixzh** Chinese sentence "
         "with English words, **mixen** English sentence with Chinese words.", ""]

    L += ["## 1. Overall", ""]
    rows = []
    for label in labels:
        sp = spans_of(runs, sentences, label=label)
        clips = [c for c in runs[label].values() if c["ran"]]
        rows.append([label, f"{len(clips)}/{len(runs[label])}", rate(sp),
                     cell(sum(c["reward"] == 1 for c in clips), len(clips)),
                     f"{sum(s['digit_error'] for s in sp) / max(len(sp), 1):.1%}"]
                    + [rate(sp, lambda s, n=n: n in s["heard_by"]) for n in LISTENERS])
    L += table(["Voice model", "Clips", "Numbers passed", "Sentences fully right", "Digit errors (median listener)"]
               + [f"Heard by {n}" for n in LISTENERS], rows)

    L += ["", "## 2. Is it the language mix? (numbers written as digits)", "",
          "If mixed sentences fail more than both one-language controls, the switch is the problem. "
          "If a control fails as much, it's numbers in that language, not the mix.", ""]
    rows = [[label] + [rate(spans_of(runs, sentences, label=label, frame=f, form="digits")) for f in FRAMES]
            for label in labels]
    rows.append(["**all models**"] + [rate(spans_of(runs, sentences, frame=f, form="digits")) for f in FRAMES])
    L += table(["Voice model"] + [f"{f} ({FRAME_NAMES[f]})" for f in FRAMES], rows)

    L += ["", "## 3. Which kind of number? (digits, all models)", ""]
    rows = []
    for t, desc in TYPES.items():
        rows.append([f"**{t}**: {desc}"] + [rate(spans_of(runs, sentences, type=t, frame=f, form="digits"))
                                            for f in FRAMES]
                    + [rate(spans_of(runs, sentences, type=t, form="digits"))])
    L += table(["Kind of number"] + list(FRAMES) + ["all frames"], rows)

    L += ["", "By voice model (digits, all frames):", ""]
    rows = [[t] + [rate(spans_of(runs, sentences, label=label, type=t, form="digits")) for label in labels]
            for t in TYPES]
    L += table(["Kind of number"] + labels, rows)

    L += ["", "## 4. Does spelling the number out fix it? (first number of each kind only)", "",
          "Same sentence, number written as digits vs as words. If words fix it, the voice fails at turning "
          "digits into words (text normalization), not at saying them.", ""]
    rows = []
    for f in FRAMES:
        rows.append([f] + [rate(spans_of(runs, sentences, frame=f, form=form, item="a")) for form in ("digits", "words")])
    for t in TYPES:
        rows.append([f"{t} (all frames)"] + [rate(spans_of(runs, sentences, type=t, form=form, item="a"))
                                             for form in ("digits", "words")])
    rows.append(["**all**"] + [rate(spans_of(runs, sentences, form=form, item="a")) for form in ("digits", "words")])
    L += table(["Frame / kind", "Digits", "Words"], rows)
    rows = [[label] + [rate(spans_of(runs, sentences, label=label, form=form, item="a")) for form in ("digits", "words")]
            for label in labels]
    L += ["", "By voice model:", ""] + table(["Voice model", "Digits", "Words"], rows)
    L += ["", "By voice model and frame (digits -> words):", ""]
    rows = [[label] + [rate(spans_of(runs, sentences, label=label, frame=f, form="digits", item="a")) + " -> "
                       + rate(spans_of(runs, sentences, label=label, frame=f, form="words", item="a")) for f in FRAMES]
            for label in labels]
    L += table(["Voice model"] + list(FRAMES), rows)

    L += ["", "## 5. Is it the voice or the listener?", "",
          "Each listener's own pass rate by frame, all models and forms. A listener that is low on one frame "
          "for every voice model is weak there itself; the 2-of-3 rule protects against one weak listener.", ""]
    rows = [[n] + [rate(spans_of(runs, sentences, frame=f), lambda s, n=n: n in s["heard_by"]) for f in FRAMES]
            for n in LISTENERS]
    L += table(["Listener"] + list(FRAMES), rows)
    refused = {label: [sid for sid, c in runs[label].items() if c["ran"] and REFUSAL.search(c["transcripts"].get("muse", ""))]
               for label in labels}
    L += ["", "Muse sometimes refuses (phone numbers are \"sensitive\") or says no audio was attached. Then a number "
          "passes only if both other listeners heard it:", ""]
    L += table(["Voice model", "Clips where Muse refused", "Numbers failed only because of it (1 of the other 2 heard it)"],
               [[label, cell(len(refused[label]), sum(c["ran"] for c in runs[label].values())),
                 str(sum(1 for sid in refused[label] for s in runs[label][sid]["spans"]
                         if not s["found"] and len(s["heard_by"]) == 1))] for label in labels])

    L += ["", "## 6. Every failed number", "",
          "Failed = fewer than 2 of 3 listeners wrote the value.", ""]
    failed = [s for s in spans_of(runs, sentences) if not s["found"]]
    for s in sorted(failed, key=lambda s: (s["sid"], s["label"])):
        heard = "; ".join(f"{n}: `{s['transcripts'].get(n, '').strip()}`" for n in LISTENERS)
        L.append(f"- **{s['label']}** `{s['sid']}` number **{s['span']}** in \"{s['text']}\" "
                 f"(digit errors {s['digit_error']:.0%}). {heard}")
    if not failed:
        L.append("None.")

    L += ["", "## Runs", ""] + table(["Label", "Run ID"], [[l, f"`{r}`"] for l, r in run_ids.items()])
    return "\n".join(L) + "\n"


def cmd_report(args: list[str]) -> None:
    pairs = [a.split("=", 1) for a in args]
    if not pairs:
        sys.exit(__doc__)
    sentences = load_sentences()
    RESULTS.mkdir(exist_ok=True)
    runs = {}
    for label, run_id in pairs:
        runs[label] = load_run(label, download(label, run_id), sentences)
        (RESULTS / f"{label}.json").write_text(json.dumps(runs[label], ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / "runs.json").write_text(json.dumps(dict(pairs), indent=2))
    text = report(runs, sentences, dict(pairs))
    (RESULTS / "report.md").write_text(text, encoding="utf-8")
    print(text.split("## 6.")[0])
    print(f"Wrote {(RESULTS / 'report.md').relative_to(ROOT.parent)}")


# ---------- blind human check ----------

def cmd_labels_make(args: list[str]) -> None:
    n = int(args[0]) if args else 30
    if (LABELS / "sheet.csv").exists():
        sys.exit("labels/sheet.csv already exists; move it first so labels aren't lost")
    clips = [(label, sid, c) for label in json.loads((RESULTS / "runs.json").read_text())
             for sid, c in json.loads((RESULTS / f"{label}.json").read_text()).items() if c["ran"]]
    random.Random(0).shuffle(clips)
    clips = clips[:n]
    (LABELS / "audio").mkdir(parents=True, exist_ok=True)
    key = {}
    with open(LABELS / "sheet.csv", "w", encoding="utf-8-sig", newline="") as f:
        sheet = csv.writer(f)
        sheet.writerow(["clip", "sentence", "numbers", "human", "note"])
        for i, (label, sid, c) in enumerate(clips, 1):
            name = f"clip{i:02d}.mp3"
            shutil.copy(c["audio"], LABELS / "audio" / name)
            sheet.writerow([name, c["text"], "; ".join(s["span"] for s in c["spans"]), "", ""])
            key[name] = {"label": label, "sid": sid, "grader_pass": c["reward"] == 1}
    (LABELS / "key.json").write_text(json.dumps(key, indent=2))
    print(f"Wrote labels/sheet.csv and {len(clips)} clips in labels/audio/")


def cmd_labels_score(_args) -> None:
    key = json.loads((LABELS / "key.json").read_text())
    with open(LABELS / "sheet.csv", encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["human"].strip().lower()[:1] in ("y", "n")]
    pairs = [(r["human"].strip().lower().startswith("y"), key[r["clip"]]["grader_pass"], r) for r in rows]
    if not pairs:
        sys.exit("No labels yet: put y or n in the human column of labels/sheet.csv")
    n = len(pairs)
    agree = sum(h == g for h, g, _ in pairs) / n
    ph, pg = sum(h for h, _, _ in pairs) / n, sum(g for _, g, _ in pairs) / n
    chance = ph * pg + (1 - ph) * (1 - pg)
    kappa = (agree - chance) / (1 - chance) if chance < 1 else 1.0
    print(f"{n} clips labeled. Agreement {agree:.0%}, Cohen's kappa {kappa:.2f}. "
          f"Human passed {ph:.0%}, grader passed {pg:.0%}.")
    # Sensitivity check: when Muse refused, let 1 of the other 2 listeners be enough.
    runs = {label: json.loads((RESULTS / f"{label}.json").read_text()) for label in {key[r["clip"]]["label"] for r in rows}}

    def lenient(info):
        c = runs[info["label"]][info["sid"]]
        refused = bool(REFUSAL.search(c["transcripts"].get("muse", "")))
        return all(len(s["heard_by"]) >= 2 or (refused and s["heard_by"]) for s in c["spans"])
    alt = [(h, lenient(key[r["clip"]])) for h, _, r in pairs]
    agree2 = sum(h == g for h, g in alt) / n
    pg2 = sum(g for _, g in alt) / n
    chance2 = ph * pg2 + (1 - ph) * (1 - pg2)
    print(f"If a Muse refusal counts as an abstention: agreement {agree2:.0%}, "
          f"kappa {(agree2 - chance2) / (1 - chance2):.2f}.")
    for h, g, r in pairs:
        if h != g:
            info = key[r["clip"]]
            print(f"  {r['clip']} {info['label']} {info['sid']}: human {'pass' if h else 'fail'}, "
                  f"grader {'pass' if g else 'fail'}. {r['note']}")


def main() -> None:
    commands = {"report": cmd_report, "labels-make": cmd_labels_make, "labels-score": cmd_labels_score}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
