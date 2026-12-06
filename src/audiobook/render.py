"""Speak a chapter with Kokoro, a local text-to-speech model, and save it as WAV.

The model runs on the CPU, offline. Nothing is sent to an outside service, so
no API keys are needed and the manuscript never leaves the machine.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from .narration import Chapter

# Pinned model files (kokoro-onnx release model-files-v1.0). scripts/fetch_models.sh
# downloads them, and load_model() refuses files whose hash does not match.
MODEL_FILES = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}

PAUSE_AFTER = {"heading": 0.9, "text": 0.45}  # seconds of silence after each item


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_model(models_dir: Path):
    """Check the pinned hashes, then load Kokoro."""
    for name, expected in MODEL_FILES.items():
        path = models_dir / name
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: run scripts/fetch_models.sh")
        if sha256(path) != expected:
            raise ValueError(f"{path} does not match its pinned SHA-256; refusing to load it")
    from kokoro_onnx import Kokoro  # imported here so tests run without the model

    return Kokoro(str(models_dir / "kokoro-v1.0.int8.onnx"), str(models_dir / "voices-v1.0.bin"))


def render_chapter(model, chapter: Chapter, wav: Path, *, voice: str, speed: float) -> None:
    import soundfile as sf

    pieces: list[np.ndarray] = []
    rate = 24000
    for item in chapter.items:
        samples, rate = model.create(item.text, voice=voice, speed=speed, lang="en-us")
        pieces.append(samples)
        pieces.append(np.zeros(int(rate * PAUSE_AFTER[item.kind]), dtype=np.float32))
    sf.write(str(wav), np.concatenate(pieces), rate)
