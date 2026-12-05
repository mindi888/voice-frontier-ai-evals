"""SenseVoice-Small speech recognition as a private web service on Modal.

Deploy:  modal deploy modal_services/sensevoice.py
Test:    modal run modal_services/sensevoice.py --audio audio/alt01.m4a
The endpoint requires a Modal proxy token (our Valkyrie secret modal-model-key).
POST JSON {"audio_b64": "...", "filename": "audio.m4a", "language": "auto"}
  -> {"text": "...", "raw": "..."}
"""
import base64
import re
import tempfile

import modal

MODEL_ID = "FunAudioLLM/SenseVoiceSmall"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg")
    .pip_install("torch==2.5.1", "torchaudio==2.5.1", "funasr", "huggingface_hub",
                 "modelscope", "fastapi[standard]")
    .run_commands(f"python -c \"from huggingface_hub import snapshot_download; snapshot_download('{MODEL_ID}')\"")
)
app = modal.App("sensevoice-asr", image=image)


@app.cls(gpu="T4", scaledown_window=300, timeout=600)
class SenseVoice:
    @modal.enter()
    def load(self):
        from funasr import AutoModel
        self.model = AutoModel(model=MODEL_ID, hub="hf", device="cuda:0", disable_update=True)

    def _transcribe(self, audio: bytes, filename: str, language: str) -> dict:
        suffix = "." + filename.rsplit(".", 1)[-1] if "." in filename else ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix) as f:
            f.write(audio)
            f.flush()
            result = self.model.generate(input=f.name, cache={}, language=language or "auto",
                                         use_itn=True, batch_size_s=60)
        raw = "".join(r["text"] for r in result)
        return {"text": re.sub(r"<\|[^|]*\|>", "", raw).strip(), "raw": raw}

    @modal.method()
    def transcribe(self, audio: bytes, filename: str = "audio.wav", language: str = "auto") -> dict:
        return self._transcribe(audio, filename, language)

    @modal.fastapi_endpoint(method="POST", requires_proxy_auth=True)
    def web(self, body: dict) -> dict:
        return self._transcribe(base64.b64decode(body["audio_b64"]), body.get("filename", "audio.wav"),
                                body.get("language", "auto"))


@app.local_entrypoint()
def main(audio: str):
    from pathlib import Path
    print(SenseVoice().transcribe.remote(Path(audio).read_bytes(), Path(audio).name))
