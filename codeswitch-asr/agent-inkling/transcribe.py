"""Transcribe the task's audio file with Inkling on a Modal endpoint (copy of muse-agent).

Same request as muse-agent, plus: the prompt asks for simplified Chinese characters, and
the request is retried while the endpoint is waking up (503) since it scales to zero.

The endpoint accepted WAV but rejected m4a, so the recording is converted first.
Uses the Python standard library plus ffmpeg (or afconvert on a Mac).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

PROMPT = ("Transcribe this recording exactly as spoken. The speaker mixes English and "
          "Mandarin Chinese. Write each word in the language and script it was spoken in: "
          "do not translate. Write all Chinese in simplified characters (简体字), never "
          "traditional characters. Reply with only the transcript.")
AUDIO_EXTS = {".m4a", ".mp4", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".webm", ".flac", ".aiff", ".mov", ".caf"}


def to_wav(audio: Path) -> bytes:
    """Return the recording as 16 kHz mono 16-bit WAV bytes."""
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "audio.wav"
        if shutil.which("ffmpeg"):
            command = ["ffmpeg", "-loglevel", "error", "-i", str(audio),
                       "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(out)]
        else:
            command = ["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(audio), str(out)]
        subprocess.run(command, check=True)
        return out.read_bytes()


def transcribe(audio: Path, base_url: str, model: str, effort: str, api_key: str) -> dict:
    payload = {
        "model": model,
        "reasoning_effort": effort,
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "input_audio", "input_audio": {
                "data": base64.b64encode(to_wav(audio)).decode(), "format": "wav"}},
        ]}],
    }
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    deadline = time.time() + 480  # the endpoint can take minutes to wake from zero containers
    while True:
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.load(response)
        except urllib.error.HTTPError as err:
            body = err.read().decode(errors="replace")[:500]
            if err.code in (502, 503, 504) and time.time() < deadline:
                print(f"Endpoint not ready ({err.code}: {body}); retrying in 20s", flush=True)
                time.sleep(20)
                continue
            raise SystemExit(f"Inkling returned {err.code}: {body}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem_statement_path")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--reasoning-effort", default="low")
    parser.add_argument("--audio-dir", default="/app")
    args = parser.parse_args()

    folder = Path(args.audio_dir)
    found = sorted(p for p in folder.glob("audio.*") if p.suffix.lower() in AUDIO_EXTS)
    if not found:
        raise SystemExit(f"No audio.* file found in {folder}")
    reply = transcribe(found[0], args.base_url, args.model, args.reasoning_effort,
                       os.environ["OPENAI_API_KEY"])

    logs = Path(os.environ.get("OUTPUT_DIR", "/logs/agent"))
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "response.json").write_text(json.dumps(reply, ensure_ascii=False, indent=2), encoding="utf-8")
    choice = reply["choices"][0]
    text = (choice["message"].get("content") or "").strip()
    if not text and choice.get("finish_reason") == "length":
        raise SystemExit("Inkling ran out of tokens before writing a transcript")
    (folder / "answer.txt").write_text(text + "\n", encoding="utf-8")
    (logs / "answer.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
