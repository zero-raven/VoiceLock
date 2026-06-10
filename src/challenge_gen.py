"""
src/challenge_gen.py
--------------------
Generates a random N-digit challenge sequence for VoiceLock.

The challenge is displayed to the user on the OLED and must be spoken back
for authentication.  Keeping generation logic isolated here makes it trivial
to swap in future strategies (e.g. phonetically distinct digits only).
"""

import random
import yaml
from pathlib import Path

# ---------------------------------------------------------------------------
# Load settings once at module level — avoids repeated file I/O
# ---------------------------------------------------------------------------
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"

with open(_CONFIG_PATH, "r") as _f:
    _cfg = yaml.safe_load(_f)

_NUM_DIGITS   = _cfg["challenge"]["num_digits"]
_DIGIT_MIN    = _cfg["challenge"]["digit_range"][0]
_DIGIT_MAX    = _cfg["challenge"]["digit_range"][1]

# Spoken word equivalents used for comparison with ASR output
DIGIT_WORDS = {
    0: "zero",  1: "one",   2: "two",   3: "three", 4: "four",
    5: "five",  6: "six",   7: "seven", 8: "eight", 9: "nine",
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_challenge(num_digits: int = _NUM_DIGITS) -> list[int]:
    """Return a list of *num_digits* random integers in [_DIGIT_MIN, _DIGIT_MAX].

    Example:
        >>> ch = generate_challenge()
        >>> len(ch) == 3
        True
    """
    return [random.randint(_DIGIT_MIN, _DIGIT_MAX) for _ in range(num_digits)]


def challenge_to_string(digits: list[int], separator: str = " ") -> str:
    """Convert a digit list to a display string.

    Args:
        digits:    List of integers, e.g. [3, 7, 1]
        separator: Character(s) placed between digits.

    Returns:
        Human-readable string, e.g. ``"3 7 1"``
    """
    return separator.join(str(d) for d in digits)


def challenge_to_words(digits: list[int]) -> list[str]:
    """Return the spoken-word form of each digit.

    Used to compare against ASR transcription output.

    Returns:
        e.g. ``["three", "seven", "one"]``
    """
    return [DIGIT_WORDS[d] for d in digits]
