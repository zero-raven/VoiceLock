"""
src/auth_pipeline.py
--------------------
Orchestrates one complete VoiceLock authentication attempt.

Keeps main.py minimal by encapsulating the full pipeline here:
  1. Generate 3-digit challenge
  2. Display challenge on OLED
  3. Record audio
  4. Run anti-spoof check
  5. Recognise spoken digits (Vosk)
  6. Verify speaker identity (SpeechBrain ECAPA-TDNN)
  7. Activate relay / LED feedback
  8. Return AuthResult

This module has no side effects at import time. It is purely functional once
each step's dependencies are ready.
"""

from dataclasses import dataclass

from src.challenge_gen import generate_challenge, challenge_to_string
from src.oled_display import show_challenge, show_text
from src.audio_capture import record_audio
from src.anti_spoof import verify_audio_is_real
from src.digit_recognizer import recognize_digits
from src.speaker_verifier import verify_speaker
from src.lock_controller import unlock_door, deny_feedback


@dataclass
class AuthResult:
    """Immutable record of a single authentication attempt."""

    challenge: list[int]
    spoken_digits: list[int]
    digits_match: bool
    anti_spoof_passed: bool
    spoof_probability: float
    speaker_granted: bool
    similarity_score: float
    granted: bool

    def __str__(self) -> str:
        status = "GRANT" if self.granted else "DENY"
        return (
            f"{status}\n"
            f"  Challenge      : {self.challenge}\n"
            f"  Spoken digits  : {self.spoken_digits}\n"
            f"  Digit match    : {self.digits_match}\n"
            f"  Anti-spoof     : {self.spoof_probability:.2f}% spoof  "
            f"({'pass' if self.anti_spoof_passed else 'fail'})\n"
            f"  Speaker score  : {self.similarity_score:.4f}  "
            f"({'pass' if self.speaker_granted else 'fail'})"
        )


def run_auth_pipeline() -> AuthResult:
    """Execute one full authentication cycle and return an AuthResult."""
    challenge = generate_challenge()
    print(f"\n[Pipeline] Challenge: {challenge_to_string(challenge)}")

    try:
        show_text("Say the digits:")
        import time
        time.sleep(0.8)
        show_challenge(challenge)
    except Exception as e:
        print(f"[Pipeline] OLED skipped: {e}")

    wav_path = record_audio()

    anti_spoof_passed, spoof_probability, _anti_spoof_scores = verify_audio_is_real(wav_path)

    spoken_digits = recognize_digits(wav_path)
    digits_match = (spoken_digits == challenge)
    print(
        f"[Pipeline] Spoken: {spoken_digits}  |  "
        f"Expected: {challenge}  |  Match: {digits_match}"
    )

    speaker_granted, similarity = verify_speaker(wav_path)

    granted = digits_match and anti_spoof_passed and speaker_granted

    if granted:
        unlock_door()
    else:
        deny_feedback()

    return AuthResult(
        challenge=challenge,
        spoken_digits=spoken_digits,
        digits_match=digits_match,
        anti_spoof_passed=anti_spoof_passed,
        spoof_probability=spoof_probability,
        speaker_granted=speaker_granted,
        similarity_score=similarity,
        granted=granted,
    )
