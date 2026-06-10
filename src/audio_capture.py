"""
src/audio_capture.py
--------------------
Records audio from the default system microphone and saves a WAV file.

Spec (required by both Vosk and SpeechBrain):
  - Sample rate : 16,000 Hz
  - Channels    : 1 (mono)
  - Bit depth   : 16-bit PCM (int16)

Depends on: sounddevice, numpy, wave (stdlib)
"""

import wave
import yaml
import numpy as np
import sounddevice as sd
from pathlib import Path

# ---------------------------------------------------------------------------
# Load settings
# ---------------------------------------------------------------------------
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"

with open(_CONFIG_PATH, "r") as _f:
    _cfg = yaml.safe_load(_f)

_SAMPLE_RATE    = _cfg["audio"]["sample_rate"]       # 48000
_CHANNELS       = _cfg["audio"]["channels"]          # 1
_SAMPLE_WIDTH   = _cfg["audio"]["sample_width"]      # 2 bytes → int16
_RECORD_SECONDS = _cfg["audio"]["record_seconds"]    # 3
_TEMP_WAV_PATH  = Path(_cfg["audio"]["temp_wav_path"])


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def record_audio(
    duration: float = _RECORD_SECONDS,
    output_path: Path = _TEMP_WAV_PATH,
    sample_rate: int = _SAMPLE_RATE,
) -> Path:
    """Record *duration* seconds of audio and save to *output_path* as WAV.

    The recording is blocking — the function returns only after capture is done.

    Args:
        duration:    Recording length in seconds.
        output_path: Destination WAV file path.
        sample_rate: Sampling rate in Hz (must match ASR model expectation).

    Returns:
        Resolved Path to the saved WAV file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"[Audio] Recording {duration}s at {sample_rate} Hz …")

    # Capture audio as float32 then convert to int16 PCM
    recording = sd.rec(
        frames=int(duration * sample_rate),
        samplerate=sample_rate,
        channels=_CHANNELS,
        dtype="int16",
        device=1,
        blocking=True,   # Wait until capture is complete
    )

    _save_wav(recording, output_path, sample_rate)
    print(f"[Audio] Saved: {output_path}")
    return output_path.resolve()


def _save_wav(audio_data: np.ndarray, path: Path, sample_rate: int):
    """Write a numpy int16 array to a WAV file using the stdlib wave module.

    Args:
        audio_data:  Shape (N, channels) or (N,) numpy int16 array.
        path:        Output file path.
        sample_rate: Sample rate in Hz.
    """
    # Ensure 2-D for wave writing
    if audio_data.ndim == 1:
        audio_data = audio_data[:, np.newaxis]

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(_CHANNELS)
        wf.setsampwidth(_SAMPLE_WIDTH)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_data.tobytes())


def get_temp_wav_path() -> Path:
    """Return the configured temporary WAV recording path."""
    return _TEMP_WAV_PATH
