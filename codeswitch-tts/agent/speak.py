"""Read one code-switched sentence aloud with an ElevenLabs voice, then have three
speech-to-text listeners write down what they hear.

The listeners are copied from codeswitch-asr by build_tasks.py, so they match the
transcription test. The audio is saved to /logs/agent/speech.mp3.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path

import asr_listeners  # copy of codeswitch-asr/agent/transcribe.py
import muse_listener  # copy of codeswitch-asr/muse-agent/transcribe.py

TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/"
MUSE_MODEL = "meta-models/Muse-Spark-Open-816B-A42B"


def speak(text: str, model: str, voice_id: str, key: str) -> bytes:
    request = urllib.request.Request(
        TTS_URL + voice_id + "?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": model}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return response.read()
    except urllib.error.HTTPError as err:
        raise SystemExit(f"ElevenLabs speech returned {err.code}: {err.read().decode(errors='replace')[:500]}")


def pick_voice(key: str) -> str:
    """The same voice every time: the first built-in (premade) voice by name,
    or the first voice of any kind. Prints the choices to the run log."""
    request = urllib.request.Request("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            voices = json.load(response)["voices"]
    except urllib.error.HTTPError as err:
        raise SystemExit(f"ElevenLabs voice list returned {err.code}: {err.read().decode(errors='replace')[:500]}")
    if not voices:
        raise SystemExit("This ElevenLabs account has no voices; add one in the ElevenLabs website")
    voices.sort(key=lambda v: (v.get("category") != "premade", v.get("name", ""), v["voice_id"]))
    for v in voices:
        print(f"voice {v['voice_id']}  {v.get('category')}  {v.get('name')}  {v.get('labels')}")
    print("using", voices[0]["voice_id"], voices[0].get("name"))
    return voices[0]["voice_id"]


def listen(audio: Path, args) -> dict:
    """Each listener's transcript. A listener that errors fails the task, so an
    outage is never scored as the voice's mistake."""
    eleven, modal_key = os.environ["ELEVENLABS_API_KEY"], os.environ["MODAL_PROXY_KEY"]
    scribe, _ = asr_listeners.elevenlabs(audio, "scribe_v3", eleven, "auto", "none")
    reply = muse_listener.transcribe(audio, args.muse_url, MUSE_MODEL, "low", modal_key)
    muse = reply["choices"][0]["message"].get("content") or ""
    if not muse and reply["choices"][0].get("finish_reason") == "length":
        raise SystemExit("Muse ran out of tokens before writing a transcript")
    sense, _ = asr_listeners.sensevoice(audio, args.sensevoice_url, modal_key, "auto")
    return {"scribe": scribe.strip(), "muse": muse.strip(), "sensevoice": sense.strip()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem_statement_path")
    parser.add_argument("--model", default="eleven_v3")
    parser.add_argument("--voice-id", required=True)
    parser.add_argument("--muse-url", required=True)
    parser.add_argument("--sensevoice-url", required=True)
    parser.add_argument("--audio-dir", default="/app")
    args = parser.parse_args()

    text = Path(args.problem_statement_path).read_text(encoding="utf-8").strip()
    logs = Path(os.environ.get("OUTPUT_DIR", "/logs/agent"))
    logs.mkdir(parents=True, exist_ok=True)
    if args.voice_id == "auto":
        args.voice_id = pick_voice(os.environ["ELEVENLABS_API_KEY"])
    audio = logs / "speech.mp3"
    audio.write_bytes(speak(text, args.model, args.voice_id, os.environ["ELEVENLABS_API_KEY"]))

    result = json.dumps({"model": args.model, "voice_id": args.voice_id, "text": text,
                         "listeners": listen(audio, args)}, ensure_ascii=False, indent=2)
    (logs / "answer.txt").write_text(result, encoding="utf-8")
    Path(args.audio_dir, "answer.txt").write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
