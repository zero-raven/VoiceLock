"""
src/digit_recognizer.py
-----------------------
Offline speech recognition for spoken digit sequences using the Vosk engine.

Vosk runs entirely on-device — no internet connection required.
Model: vosk-model-small-en-us  (~40 MB, suitable for Raspberry Pi)
Download: https://alphacephei.com/vosk/models

Pipeline:
  1. Load Vosk model from the path in settings.yaml
  2. Decode the WAV file frame-by-frame
  3. Parse the final JSON result
  4. Extract only the digit words (zero–nine)
  5. Return the list of recognised integer digits

Depends on: vosk, wave (stdlib), json (stdlib)
"""

import json
import wave
import yaml
from pathlib import Path
from vosk import Model, KaldiRecognizer

# ---------------------------------------------------------------------------
# Load settings
# ---------------------------------------------------------------------------
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"

with open(_CONFIG_PATH, "r") as _f:
    _cfg = yaml.safe_load(_f)

_MODEL_PATH  = Path(_cfg["vosk"]["model_path"])
_SAMPLE_RATE = _cfg["audio"]["sample_rate"]

# Mapping from spoken word → integer value
WORD_TO_DIGIT = {
    "zero": 0, "oh": 0,          # "oh" is a common variant for zero
    "one": 1,
    "two": 2, "to": 2, "too": 2,  # common ASR confusables
    "three": 3,
    "four": 4, "for": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8, "ate": 8,
    "nine": 9,
}

# ---------------------------------------------------------------------------
# Model loader (lazy — loaded once and cached)
# ---------------------------------------------------------------------------
_model: "Model | None" = None


def _load_model() -> Model:
    """Load and cache the Vosk model.  Raises FileNotFoundError if absent."""
    global _model
    if _model is not None:
        return _model

    model_path = _MODEL_PATH.resolve()
    if not model_path.exists():
        raise FileNotFoundError(
            f"[Vosk] Model not found at: {model_path}\n"
            "Download it from https://alphacephei.com/vosk/models\n"
            "and extract it to the path set in config/settings.yaml"
        )

    print(f"[Vosk] Loading model from: {model_path}")
    _model = Model(str(model_path))
    return _model


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def recognize_digits(wav_path: "str | Path") -> list[int]:
    """Run offline speech recognition on *wav_path* and return spoken digit list.

    Args:
        wav_path: Path to a 16kHz mono 16-bit WAV file.

    Returns:
        List of integers extracted from the transcript, in spoken order.
        e.g. ``[3, 7, 1]`` if the user said "three seven one".
        Returns an empty list if no digits were recognised.
    """
    wav_path = Path(wav_path)
    if not wav_path.exists():
        raise FileNotFoundError(f"[Vosk] WAV file not found: {wav_path}")

    model = _load_model()

    with wave.open(str(wav_path), "rb") as wf:
        _validate_wav(wf, wav_path)
        rec = KaldiRecognizer(model, wf.getframerate())
        rec.SetWords(True)  # Include word-level timestamps in JSON result

        # Feed audio to recogniser in chunks
        chunk_size = 4000  # bytes (~125 ms at 16kHz 16-bit)
        while True:
            data = wf.readframes(chunk_size)
            if not data:
                break
            rec.AcceptWaveform(data)

    # Parse the final complete result
    result_json = json.loads(rec.FinalResult())
    transcript  = result_json.get("text", "").lower()
    print(f"[Vosk] Transcript: '{transcript}'")

    return _extract_digit_integers(transcript)


def _extract_digit_integers(transcript: str) -> list[int]:
    """Parse digit words out of a transcript string.

    Args:
        transcript: Lowercased ASR output, e.g. ``"three seven one"``.

    Returns:
        Ordered list of integers: ``[3, 7, 1]``.
    """
    digits = []
    for word in transcript.split():
        if word in WORD_TO_DIGIT:
            digits.append(WORD_TO_DIGIT[word])
    return digits


def _validate_wav(wf, wav_path: Path):
    """Warn if the WAV file doesn't match the expected format."""
    if wf.getnchannels() != 1:
        print(f"[Vosk] WARNING: {wav_path.name} is not mono — recognition may fail.")
    if wf.getsampwidth() != 2:
        print(f"[Vosk] WARNING: {wav_path.name} is not 16-bit — recognition may fail.")
    if wf.getframerate() != _SAMPLE_RATE:
        print(
            f"[Vosk] WARNING: sample rate {wf.getframerate()} Hz != "
            f"expected {_SAMPLE_RATE} Hz — recognition may fail."
        )
