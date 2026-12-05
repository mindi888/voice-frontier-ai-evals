"""Test 2: can a text-to-speech model speak mixed English/Mandarin?

The 30 sentences in scripts.csv go to ElevenLabs text-to-speech. Each clip is graded two ways:
  1. Round trip: one fixed speech-to-text listener (default scribe_v3 with zh+en hints)
     transcribes the clip, and grader/grade.py scores it exactly like the human recordings.
     The human recordings go through the same listener, as the baseline.
  2. People: a blind rating page. Each rater scores whether the Chinese parts sound native,
     and flags any Chinese word said wrong (wrong word, tone or reading, e.g. 行长 as xíng zhǎng).

Steps (run from codeswitch-asr/; key in ELEVENLABS_API_KEY or a line in codeswitch-asr/.env):
  python3 tts/tts_eval.py models                 list TTS models and their languages
  python3 tts/tts_eval.py voices                 list voices on the account
  python3 tts/tts_eval.py synth                  scripts.csv -> tts/audio/<setting>/<id>.mp3
  python3 tts/tts_eval.py asr                    transcribe + grade every clip and the human recordings
  python3 tts/tts_eval.py rating-page            build tts/rating/ (open index.html, rate, download CSV)
  python3 tts/tts_eval.py report                 results/tts_comparison.md (put CSVs in tts/ratings/)

A setting is label=model_id or label=model_id:voice_id, e.g. --setting v3-george=eleven_v3:JBFq...
Clips and transcripts already on disk are reused, so every step can be rerun cheaply.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import os
import random
import re
import shutil
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from itertools import combinations
from pathlib import Path

TTS_DIR = Path(__file__).resolve().parent
ROOT = TTS_DIR.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "grader"))
sys.path.insert(0, str(ROOT / "agent"))
from build_tasks import AUDIO_EXTS, load_scripts  # noqa: E402
from grade import grade  # noqa: E402
from transcribe import transcribe  # noqa: E402

API = "https://api.elevenlabs.io/v1"
DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"  # "George", an ElevenLabs premade voice
DEFAULT_SETTINGS = ["v3=eleven_v3", "multilingual-v2=eleven_multilingual_v2", "flash-v2.5=eleven_flash_v2_5"]
HUMAN = "human"
AUDIO = TTS_DIR / "audio"
TRANSCRIPTS = TTS_DIR / "transcripts"
RATING = TTS_DIR / "rating"
RATINGS = TTS_DIR / "ratings"
RESULTS = ROOT / "results"
NATIVE_LABELS = {1: "English accent", 2: "Some accent", 3: "Native"}


# ---------- ElevenLabs ----------

def api_key() -> str:
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    env_file = ROOT / ".env"
    if not key and env_file.is_file():
        for line in env_file.read_text().splitlines():
            if line.strip().startswith("ELEVENLABS_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("'\"")
    if not key:
        sys.exit("Set ELEVENLABS_API_KEY, or put ELEVENLABS_API_KEY=... in codeswitch-asr/.env")
    os.environ["ELEVENLABS_API_KEY"] = key  # transcribe() reads it from here
    return key


def call(path: str, body: dict | None = None) -> bytes:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(API + path, data=data, headers={
        "xi-api-key": api_key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return response.read()
    except urllib.error.HTTPError as err:
        sys.exit(f"{path} returned {err.code}: {err.read().decode(errors='replace')[:500]}")


def parse_setting(text: str) -> dict:
    label, _, rest = text.partition("=")
    model, _, voice = rest.partition(":")
    if not label or not model or label == HUMAN:
        sys.exit(f"Bad setting '{text}': use label=model_id or label=model_id:voice_id")
    return {"label": label, "model_id": model, "voice_id": voice or DEFAULT_VOICE}


def cmd_models(_args) -> None:
    for m in json.loads(call("/models")):
        if m.get("can_do_text_to_speech"):
            langs = ", ".join(l.get("language_id", "") for l in m.get("languages", []))
            print(f"{m['model_id']:28} {m.get('name', '')}\n{'':28} languages: {langs}")


def cmd_voices(_args) -> None:
    for v in json.loads(call("/voices")).get("voices", []):
        labels = ", ".join(f"{k}={val}" for k, val in (v.get("labels") or {}).items())
        print(f"{v['voice_id']}  {v['name']:24} {v.get('category', '')}  {labels}")


def cmd_synth(args) -> None:
    scripts = load_scripts()
    for setting in map(parse_setting, args.setting or DEFAULT_SETTINGS):
        folder = AUDIO / setting["label"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "setting.json").write_text(json.dumps(setting, indent=2))
        for sid, gold in scripts.items():
            out = folder / f"{sid}.mp3"
            if out.exists() and not args.force:
                continue
            body = {"text": gold["text"], "model_id": setting["model_id"]}
            out.write_bytes(call(f"/text-to-speech/{setting['voice_id']}?output_format=mp3_44100_128", body))
            print(f"{setting['label']}/{out.name}")
        print(f"{setting['label']}: {len(list(folder.glob('*.mp3')))} clips in {folder.relative_to(ROOT)}")


# ---------- round trip through speech-to-text ----------

def clips() -> dict:
    """{setting label: {clip key: audio path}}; the human recordings are the 'human' setting."""
    scripts = load_scripts()
    found = {HUMAN: {}}
    for path in sorted((ROOT / "audio").iterdir()):
        sid = re.match(r"[a-z]+\d+", path.stem.lower())
        if path.suffix.lower() in AUDIO_EXTS and sid and sid.group(0) in scripts:
            found[HUMAN][path.stem] = path
    for folder in sorted(p for p in AUDIO.glob("*") if p.is_dir()):
        found[folder.name] = {p.stem: p for p in sorted(folder.glob("*.mp3")) if p.stem in scripts}
    return found


def script_id(key: str) -> str:
    return re.match(r"[a-z]+\d+", key).group(0)


def cmd_asr(args) -> None:
    api_key()
    scripts = load_scripts()
    listener = f"{args.asr_model}_{args.language_code}_{args.secondary}"
    TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
    for label, files in clips().items():
        cache_file = TRANSCRIPTS / f"{label}__{listener}.json"
        cache = json.loads(cache_file.read_text()) if cache_file.is_file() else {}
        for key, path in files.items():
            if key not in cache or args.force:
                text, _ = transcribe(path, "elevenlabs", args.asr_model, "", args.language_code, args.secondary)
                cache[key] = text.strip()
                cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=2))
        rows = {key: {"transcript": cache[key], **grade(cache[key], scripts[script_id(key)])} for key in files}
        if rows:
            out = RESULTS / f"tts-{label}.json"
            out.write_text(json.dumps({"listener": listener, "clips": rows}, ensure_ascii=False, indent=2))
            n = len(rows)
            print(f"{label:18} {n:3} clips  critical spans {sum(r['reward'] for r in rows.values()) / n:.1%}"
                  f"  MER {sum(r['mer'] for r in rows.values()) / n:.1%}"
                  f"  switch points {sum(r['switch_point_acc'] for r in rows.values()) / n:.1%}")


# ---------- blind rating page ----------

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Mixed English/Chinese speech: rating</title>
<style>
body{font:16px/1.5 -apple-system,system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#222}
.clip{border:1px solid #ddd;border-radius:10px;padding:1rem;margin:1rem 0}
.clip.done{border-color:#7a7;background:#f6fbf6}
.text{font-size:1.15rem;margin:.4rem 0 .6rem} .zh{background:#fff3c4}
audio{width:100%} fieldset{border:0;padding:0;margin:.5rem 0} legend{font-weight:600}
label{margin-right:1rem;white-space:nowrap} input[type=text]{width:100%;padding:.3rem}
#bar{position:sticky;top:0;background:#fff;padding:.6rem 0;border-bottom:1px solid #eee;z-index:1}
button{font-size:1rem;padding:.4rem .9rem} .muted{color:#777;font-size:.9rem}
</style></head><body>
<h1>Does the Chinese sound native?</h1>
<p>Each clip says the sentence shown; the <span class="zh">highlighted</span> parts are Chinese.
Some clips are synthetic and some are real people: you don't need to guess which. For each clip:</p>
<ol><li><b>Chinese parts sound like…</b> 1 = an English speaker's accent (flat or wrong tones,
English vowels), 2 = some accent, 3 = a native Mandarin speaker.</li>
<li><b>Any Chinese word said wrong?</b> A different word, a wrong tone that changes the word, or the
wrong reading of a character (行长 as xíng zhǎng, 还你钱 as huán vs hái…). Describe it in the note.</li></ol>
<p class="muted">Rate on your own without discussing. Answers save in this browser as you go.
When finished, press Download and send the CSV (it goes in tts/ratings/).</p>
<div id="bar">Your name: <input id="rater" style="width:10rem"> <span id="progress"></span>
<button id="dl">Download my ratings (CSV)</button></div>
<div id="clips"></div>
<script>
const CLIPS = __CLIPS__;
const store = JSON.parse(localStorage.getItem("cs-ratings") || "{}");
const rater = document.getElementById("rater");
rater.value = localStorage.getItem("cs-rater") || "";
rater.oninput = () => localStorage.setItem("cs-rater", rater.value.trim());
function save(){ localStorage.setItem("cs-ratings", JSON.stringify(store)); render(); }
function render(){
  let done = 0;
  for (const c of CLIPS){ const r = store[c.clip] || {};
    const ok = r.native && r.wrong !== undefined; if (ok) done++;
    document.getElementById("c-" + c.clip).classList.toggle("done", !!ok); }
  document.getElementById("progress").textContent = done + " / " + CLIPS.length + " rated";
}
const box = document.getElementById("clips");
CLIPS.forEach((c, i) => {
  const r = store[c.clip] || {};
  const div = document.createElement("div"); div.className = "clip"; div.id = "c-" + c.clip;
  const radios = (name, opts) => opts.map(([v, t]) =>
    `<label><input type="radio" name="${name}-${c.clip}" value="${v}" ${String(r[name]) === String(v) ? "checked" : ""}> ${t}</label>`).join("");
  div.innerHTML = `<div class="muted">Clip ${i + 1} (${c.clip})</div><div class="text">${c.html}</div>
    <audio controls preload="none" src="${c.src}"></audio>
    <fieldset><legend>Chinese parts sound like…</legend>${radios("native", [[1, "1 English accent"], [2, "2 Some accent"], [3, "3 Native"]])}</fieldset>
    <fieldset><legend>Any Chinese word said wrong?</legend>${radios("wrong", [[0, "No"], [1, "Yes"]])}</fieldset>
    <input type="text" placeholder="Note (which word, what you heard)" value="${(r.note || "").replace(/"/g, "&quot;")}">`;
  div.querySelectorAll("input[type=radio]").forEach(el => el.onchange = () => {
    const key = el.name.split("-")[0]; (store[c.clip] ||= {})[key] = Number(el.value); save(); });
  div.querySelector("input[type=text]").oninput = e => { (store[c.clip] ||= {}).note = e.target.value; save(); };
  box.appendChild(div);
});
render();
document.getElementById("dl").onclick = () => {
  const name = rater.value.trim();
  if (!name){ rater.focus(); rater.placeholder = "type your name first"; return; }
  const q = s => '"' + String(s ?? "").replace(/"/g, '""') + '"';
  const lines = ["rater,clip,native,wrong_word,note"];
  for (const c of CLIPS){ const r = store[c.clip]; if (!r) continue;
    lines.push([q(name), c.clip, r.native ?? "", r.wrong ?? "", q(r.note)].join(",")); }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\\n") + "\\n"], {type: "text/csv"}));
  a.download = "ratings_" + name.replace(/\\W+/g, "_") + ".csv"; a.click();
};
</script></body></html>
"""


def highlight_chinese(text: str) -> str:
    return re.sub(r"([㐀-䶿一-鿿豈-﫿][㐀-䶿一-鿿豈-﫿，。、？！\s]*)",
                  r'<span class="zh">\1</span>', html.escape(text))


def cmd_rating_page(args) -> None:
    scripts = load_scripts()
    found = clips()
    labels = [l for l in found if l != HUMAN and found[l]]
    if args.settings:
        labels = [l for l in args.settings.split(",") if l in found]
    if not args.no_human:
        labels.append(HUMAN)
    items = [(label, key, path) for label in labels for key, path in found[label].items()]
    random.Random(args.seed).shuffle(items)
    if RATING.exists():
        shutil.rmtree(RATING)
    (RATING / "clips").mkdir(parents=True)
    page_clips, key_map = [], {}
    for n, (label, key, path) in enumerate(items, 1):
        clip = f"c{n:03d}"
        shutil.copy(path, RATING / "clips" / f"{clip}{path.suffix.lower()}")
        sid = script_id(key)
        page_clips.append({"clip": clip, "src": f"clips/{clip}{path.suffix.lower()}",
                           "html": highlight_chinese(scripts[sid]["text"])})
        key_map[clip] = {"setting": label, "key": key, "script_id": sid}
    (RATING / "index.html").write_text(PAGE.replace("__CLIPS__", json.dumps(page_clips, ensure_ascii=False)))
    # The answer key sits outside the folder raters receive, so the page stays blind.
    (TTS_DIR / "rating_key.json").write_text(json.dumps(key_map, indent=2))
    print(f"{len(items)} clips from {', '.join(labels)} -> {RATING.relative_to(ROOT)}/index.html")
    print("Send raters the tts/rating/ folder (zip it); keep tts/rating_key.json to yourselves.")


# ---------- report ----------

def load_ratings() -> list[dict]:
    key_file = TTS_DIR / "rating_key.json"
    if not key_file.is_file():
        return []
    key_map = json.loads(key_file.read_text())
    rows = []
    for path in sorted(RATINGS.glob("*.csv")):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                info = key_map.get(row["clip"])
                if info and row.get("native"):
                    rows.append({**info, "rater": row["rater"].strip(), "clip": row["clip"],
                                 "native": int(row["native"]),
                                 "wrong": int(row["wrong_word"]) if row.get("wrong_word") else None,
                                 "note": row.get("note", "").strip()})
    return rows


def mean(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def fmt(value: float | None, pattern: str) -> str:
    return "-" if value is None else format(value, pattern)


def cmd_report(_args) -> None:
    scripts = load_scripts()
    asr = {}
    for path in sorted(RESULTS.glob("tts-*.json")):
        data = json.loads(path.read_text())
        asr[path.stem[len("tts-"):]] = data
    ratings = load_ratings()
    by_setting = defaultdict(list)
    for r in ratings:
        by_setting[r["setting"]].append(r)
    labels = sorted(set(asr) | set(by_setting), key=lambda l: (l == HUMAN, l))
    listeners = sorted({d["listener"] for d in asr.values()})

    lines = ["# Test 2: can text-to-speech speak mixed English/Mandarin?", "",
             "Each TTS setting read the 30 sentences in scripts.csv. **Heard back** = the clip was transcribed by "
             f"one fixed listener ({', '.join(listeners) or 'not run yet'}) and scored with grader/grade.py. "
             "The **human** row is the real recordings through the same listener: the gap to it is the TTS's fault, "
             "not the listener's. **Native** = mean rater score for the Chinese parts (1 English accent, 2 some "
             "accent, 3 native); **Wrong word** = share of ratings that flagged a Chinese word said wrong. "
             "Raters did not know which clips were synthetic.", "",
             "| Setting | Model : voice | Critical spans heard back | MER | Switch points | Native (1-3) | Wrong word | Ratings |",
             "|---|---|---|---|---|---|---|---|"]
    for label in labels:
        setting_file = AUDIO / label / "setting.json"
        setting = json.loads(setting_file.read_text()) if setting_file.is_file() else {}
        desc = f"{setting['model_id']} : {setting['voice_id'][:8]}" if setting else "real recordings"
        rows = list(asr.get(label, {}).get("clips", {}).values())
        rs = by_setting.get(label, [])
        lines.append(f"| {label} | {desc} | {fmt(mean([r['reward'] for r in rows]), '.1%')} | "
                     f"{fmt(mean([r['mer'] for r in rows]), '.1%')} | "
                     f"{fmt(mean([r['switch_point_acc'] for r in rows]), '.1%')} | "
                     f"{fmt(mean([r['native'] for r in rs]), '.2f')} | {fmt(mean([r['wrong'] for r in rs]), '.0%')} | {len(rs)} |")

    cats = sorted({s["category"] for s in scripts.values()})
    lines += ["", "## By category", "", "Critical spans heard back / mean native score.", "",
              "| Category | " + " | ".join(labels) + " |", "|---" * (len(labels) + 1) + "|"]
    for cat in cats:
        cells = []
        for label in labels:
            heard = mean([r["reward"] for k, r in asr.get(label, {}).get("clips", {}).items()
                          if scripts[script_id(k)]["category"] == cat])
            native = mean([r["native"] for r in by_setting.get(label, [])
                           if scripts[r["script_id"]]["category"] == cat])
            cells.append(f"{fmt(heard, '.0%')} / {fmt(native, '.1f')}")
        lines.append(f"| {cat} | " + " | ".join(cells) + " |")

    if ratings:
        lines += ["", "## Do the raters agree?", "",
                  "Pairs of raters on the same clip. Native: exact = same score, within 1 = scores differ by at most 1.", "",
                  "| Rater pair | Shared clips | Native exact | Native within 1 | Wrong-word agree |", "|---|---|---|---|---|"]
        by_rater = defaultdict(dict)
        for r in ratings:
            by_rater[r["rater"]][r["clip"]] = r
        for a, b in combinations(sorted(by_rater), 2):
            shared = sorted(set(by_rater[a]) & set(by_rater[b]))
            if not shared:
                continue
            pairs = [(by_rater[a][c], by_rater[b][c]) for c in shared]
            wrong_pairs = [(x, y) for x, y in pairs if x["wrong"] is not None and y["wrong"] is not None]
            lines.append(f"| {a} / {b} | {len(shared)} | {mean([x['native'] == y['native'] for x, y in pairs]):.0%} | "
                         f"{mean([abs(x['native'] - y['native']) <= 1 for x, y in pairs]):.0%} | "
                         f"{fmt(mean([x['wrong'] == y['wrong'] for x, y in wrong_pairs]), '.0%')} |")
        lines += ["", "Per rater, mean native score by setting (a rater who scores the human clips low is suspect):", "",
                  "| Rater | " + " | ".join(labels) + " |", "|---" * (len(labels) + 1) + "|"]
        for rater in sorted(by_rater):
            lines.append(f"| {rater} | " + " | ".join(
                fmt(mean([r["native"] for r in by_rater[rater].values() if r["setting"] == l]), ".2f")
                for l in labels) + " |")

    lines += ["", "## What went wrong, sentence by sentence", ""]
    for sid, gold in scripts.items():
        notes = []
        for label in labels:
            for key, r in asr.get(label, {}).get("clips", {}).items():
                if script_id(key) == sid and any(not s["found"] for s in r["spans"]):
                    missed = ", ".join(s["span"].split("|")[0] for s in r["spans"] if not s["found"])
                    notes.append(f"- **{label}** ({key}) heard back without {missed}: `{r['transcript']}`")
            for r in by_setting.get(label, []):
                if r["script_id"] == sid and (r["wrong"] or r["native"] == 1):
                    notes.append(f"- **{label}** rated {r['native']} ({NATIVE_LABELS[r['native']]}) by {r['rater']}"
                                 + (", wrong word" if r["wrong"] else "") + (f": {r['note']}" if r["note"] else ""))
        if notes:
            lines += [f"**{sid}** ({gold['category']}): {gold['text']}", ""] + notes + [""]

    out = RESULTS / "tts_comparison.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:len(labels) + 9]))
    print(f"\nWrote {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("models").set_defaults(func=cmd_models)
    sub.add_parser("voices").set_defaults(func=cmd_voices)
    p = sub.add_parser("synth")
    p.add_argument("--setting", action="append", help=f"label=model_id[:voice_id]; default {DEFAULT_SETTINGS}")
    p.add_argument("--force", action="store_true", help="remake clips that already exist")
    p.set_defaults(func=cmd_synth)
    p = sub.add_parser("asr")
    p.add_argument("--asr-model", default="scribe_v3")
    p.add_argument("--language-code", default="zh")
    p.add_argument("--secondary", default="en")
    p.add_argument("--force", action="store_true", help="transcribe again even if cached")
    p.set_defaults(func=cmd_asr)
    p = sub.add_parser("rating-page")
    p.add_argument("--settings", default="", help="comma-separated TTS labels to include (default: all)")
    p.add_argument("--no-human", action="store_true", help="leave out the real recordings (the control)")
    p.add_argument("--seed", type=int, default=7)
    p.set_defaults(func=cmd_rating_page)
    sub.add_parser("report").set_defaults(func=cmd_report)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
