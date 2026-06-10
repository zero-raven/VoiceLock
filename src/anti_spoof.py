"""
src/anti_spoof.py
-----------------
Lightweight rule-based audio spoof detection.

Uses the high-frequency energy ratio of the recorded WAV as a simple replay /
synthetic-audio signal. Returns True only when the audio passes the anti-spoof
check.
"""

from pathlib import Path

import librosa
import numpy as np
import yaml


_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"

with open(_CONFIG_PATH, "r") as _f:
    _cfg = yaml.safe_load(_f)

_HF_RATIO_THRESHOLD = _cfg.get("anti_spoof", {}).get("hf_ratio_threshold", 0.10)


def extract_features(audio_path: Path) -> dict[str, float]:
    """Extract anti-spoofing features from a WAV file."""
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    y, sr = librosa.load(audio_path, sr=None, mono=True)
    if len(y) == 0:
        raise ValueError("Audio is empty")

    spectrum = np.abs(librosa.stft(y))
    freqs = librosa.fft_frequencies(sr=sr)

    total_energy = np.sum(spectrum ** 2)
    hf_mask = freqs >= 4000
    hf_energy = np.sum(spectrum[hf_mask, :] ** 2)
    hf_ratio = float(hf_energy / total_energy) if total_energy > 0 else 0.0

    return {"hf_ratio": hf_ratio}


def decide_spoof(features: dict[str, float]) -> tuple[bool, float, dict[str, float]]:
    """Return anti-spoof decision, spoof probability, and per-feature scores."""
    hf_ratio = features["hf_ratio"]
    spoof_probability = min((hf_ratio / _HF_RATIO_THRESHOLD) * 100, 100.0)
    is_real = hf_ratio < _HF_RATIO_THRESHOLD
    scores = {"hf_ratio": spoof_probability / 100}

    return is_real, spoof_probability, scores


def verify_audio_is_real(audio_path: Path) -> tuple[bool, float, dict[str, float]]:
    """Run the anti-spoof check for a recorded WAV file."""
    features = extract_features(audio_path)
    is_real, spoof_probability, scores = decide_spoof(features)

    print("[AntiSpoof] Audio features:")
    for key, value in features.items():
        print(f"[AntiSpoof]   {key}: {value:.6f}")

    print(
        f"[AntiSpoof] Spoof probability: {spoof_probability:.2f}%  |  "
        f"Result: {'REAL' if is_real else 'SPOOF'}"
    )

    return is_real, spoof_probability, scores
