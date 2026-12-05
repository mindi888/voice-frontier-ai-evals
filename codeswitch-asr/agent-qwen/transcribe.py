"""Transcribe the task's audio file with one speech-to-text provider and save the transcript.

Providers:
  elevenlabs  ElevenLabs Scribe API            key: ELEVENLABS_API_KEY
  sensevoice  our SenseVoice service on Modal  key: MODAL_PROXY_KEY (token-id.token-secret)
  qwen        Alibaba Model Studio API         key: DASHSCOPE_API_KEY

In Valkyrie the task puts its recording at /app/audio.<ext>; the transcript goes to
/app/answer.txt (graded) and /logs/agent/ (kept for you to read).
Uses only the Python standard library, so the sandbox needs no installs.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ELEVENLABS_URL = "https://api.elevenlabs.io/v1/speech-to-text"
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


def post(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{request.full_url} returned {err.code}: "
                         f"{err.read().decode(errors='replace')[:500]}")


def elevenlabs(audio: Path, model: str, key: str, language: str, secondary: str) -> tuple[str, dict]:
    fields = [("model_id", model), ("tag_audio_events", "false")]
    if language and language != "auto":
        fields.append(("language_code", language))
    for code in secondary.split(","):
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
    reply = post(urllib.request.Request(ELEVENLABS_URL, data=body, headers={
        "xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return reply.get("text") or "", reply


def sensevoice(audio: Path, base_url: str, key: str, language: str) -> tuple[str, dict]:
    body = json.dumps({"audio_b64": base64.b64encode(audio.read_bytes()).decode(),
                       "filename": audio.name, "language": language or "auto"}).encode()
    reply = post(urllib.request.Request(base_url, data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"}))
    return reply.get("text") or "", reply


def qwen(audio: Path, model: str, base_url: str, key: str, language: str) -> tuple[str, dict]:
    data_uri = (f"data:{AUDIO_TYPES[audio.suffix.lower()]};base64,"
                f"{base64.b64encode(audio.read_bytes()).decode()}")
    options = {"enable_itn": False}
    if language and language != "auto":
        options["language"] = language
    body = json.dumps({
        "model": model, "stream": False, "asr_options": options,
        "messages": [{"role": "user", "content": [
            {"type": "input_audio", "input_audio": {"data": data_uri}}]}],
    }).encode()
    reply = post(urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"}))
    return reply["choices"][0]["message"].get("content") or "", reply


def transcribe(audio: Path, provider: str, model: str, base_url: str = "", language: str = "auto",
               secondary: str = "none") -> tuple[str, dict]:
    if provider == "elevenlabs":
        return elevenlabs(audio, model, os.environ["ELEVENLABS_API_KEY"], language, secondary)
    if provider == "sensevoice":
        return sensevoice(audio, base_url, os.environ["MODAL_PROXY_KEY"], language)
    if provider == "qwen":
        return qwen(audio, model, base_url, os.environ["DASHSCOPE_API_KEY"], language)
    raise SystemExit(f"Unknown provider {provider}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem_statement_path")
    parser.add_argument("--provider", default="elevenlabs")
    parser.add_argument("--model", default="scribe_v3")
    parser.add_argument("--base-url", default="")
    parser.add_argument("--language-code", default="auto")
    parser.add_argument("--secondary-language-codes", default="none")
    parser.add_argument("--audio-dir", default="/app")
    args = parser.parse_args()

    audio = find_audio(Path(args.audio_dir))
    text, reply = transcribe(audio, args.provider, args.model, args.base_url,
                             args.language_code, args.secondary_language_codes)
    text = text.strip()

    logs = Path(os.environ.get("OUTPUT_DIR", "/logs/agent"))
    logs.mkdir(parents=True, exist_ok=True)
    (Path(args.audio_dir) / "answer.txt").write_text(text + "\n", encoding="utf-8")
    (logs / "answer.txt").write_text(text + "\n", encoding="utf-8")
    (logs / "response.json").write_text(json.dumps(reply, ensure_ascii=False, indent=2), encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
