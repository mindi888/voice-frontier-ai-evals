"""Transcribe the task's audio file with ElevenLabs Scribe and save the transcript.

In Valkyrie the task puts its recording at /app/audio.<ext>; the transcript goes to
/app/answer.txt (graded) and /logs/agent/ (kept for you to read).
Uses only the Python standard library, so the sandbox needs no installs.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path

API_URL = "https://api.elevenlabs.io/v1/speech-to-text"
AUDIO_TYPES = {
    ".m4a": "audio/mp4", ".mp4": "audio/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav",
    ".aac": "audio/aac", ".ogg": "audio/ogg", ".opus": "audio/opus", ".webm": "audio/webm",
    ".flac": "audio/flac", ".aiff": "audio/aiff", ".mov": "video/quicktime", ".caf": "audio/x-caf",
}


def find_audio(folder: Path) -> Path:
    found = sorted(p for p in folder.glob("audio.*") if p.suffix.lower() in AUDIO_TYPES)
    if not found:
        raise SystemExit(f"No audio.* file found in {folder}")
    return found[0]


def transcribe(audio: Path, model: str, api_key: str, language_code: str = "",
               secondary_language_codes: str = "") -> dict:
    """Send one file to ElevenLabs speech-to-text and return its JSON reply."""
    fields = [("model_id", model), ("tag_audio_events", "false")]
    if language_code and language_code != "auto":
        fields.append(("language_code", language_code))
    for code in secondary_language_codes.split(","):
        if code.strip() and code.strip() != "none":
            fields.append(("secondary_language_codes", code.strip()))

    boundary = uuid.uuid4().hex
    body = b""
    for name, value in fields:
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n"
                 f"{value}\r\n").encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
             f"filename=\"{audio.name}\"\r\nContent-Type: {AUDIO_TYPES[audio.suffix.lower()]}"
             f"\r\n\r\n").encode() + audio.read_bytes() + f"\r\n--{boundary}--\r\n".encode()

    request = urllib.request.Request(API_URL, data=body, headers={
        "xi-api-key": api_key,
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        raise SystemExit(f"ElevenLabs returned {err.code}: {err.read().decode(errors='replace')[:500]}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem_statement_path")
    parser.add_argument("--model", default="scribe_v3")
    parser.add_argument("--language-code", default="auto",
                        help="e.g. zh to hint Mandarin; auto lets the model detect")
    parser.add_argument("--secondary-language-codes", default="none",
                        help="comma list, e.g. en (scribe_v3 only); none to skip")
    parser.add_argument("--audio-dir", default="/app")
    args = parser.parse_args()

    audio = find_audio(Path(args.audio_dir))
    reply = transcribe(audio, args.model, os.environ["ELEVENLABS_API_KEY"],
                       args.language_code, args.secondary_language_codes)
    text = (reply.get("text") or "").strip()

    answer = Path(args.audio_dir) / "answer.txt"
    logs = Path(os.environ.get("OUTPUT_DIR", "/logs/agent"))
    logs.mkdir(parents=True, exist_ok=True)
    answer.write_text(text + "\n", encoding="utf-8")
    (logs / "answer.txt").write_text(text + "\n", encoding="utf-8")
    (logs / "response.json").write_text(json.dumps(reply, ensure_ascii=False, indent=2), encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
