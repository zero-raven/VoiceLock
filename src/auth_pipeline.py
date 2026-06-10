"""
src/auth_pipeline.py
--------------------
Orchestrates one complete VoiceLock authentication attempt.

Keeps main.py minimal by encapsulating the full pipeline here:
  1. Generate 3-digit challenge
  2. Display challenge on OLED
  3. Record audio
  4. Recognise spoken digits  (Vosk)
  5. Verify speaker identity  (SpeechBrain ECAPA-TDNN)
  6. Activate relay / LED feedback
  7. Return AuthResult

This module has NO side effects at import time — it is purely functional once
each step's dependencies are ready.
"""

from dataclasses import dataclass, field
from pathlib import Path

from src.challenge_gen    import generate_challenge, challenge_to_words, challenge_to_string
from src.oled_display     import show_challenge, show_text
from src.audio_capture    import record_audio, get_temp_wav_path
from src.digit_recognizer import recognize_digits
from src.speaker_verifier import verify_speaker
from src.lock_controller  import unlock_door, deny_feedback


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass
class AuthResult:
    """Immutable record of a single authentication attempt."""

    challenge:          list[int]        # digits shown to user, e.g. [3, 7, 1]
    spoken_digits:      list[int]        # digits heard by ASR, e.g. [3, 7, 1]
    digits_match:       bool             # challenge == spoken_digits
    speaker_granted:    bool             # cosine similarity ≥ threshold
    similarity_score:   float            # raw cosine similarity
    granted:            bool             # overall GRANT / DENY decision

    def __str__(self) -> str:
        status = "✅ GRANT" if self.granted else "❌ DENY"
        return (
            f"{status}\n"
            f"  Challenge      : {self.challenge}\n"
            f"  Spoken digits  : {self.spoken_digits}\n"
            f"  Digit match    : {self.digits_match}\n"
            f"  Speaker score  : {self.similarity_score:.4f}  "
            f"({'pass' if self.speaker_granted else 'fail'})"
        )


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run_auth_pipeline() -> AuthResult:
    """Execute one full authentication cycle and return an AuthResult.

    Typical usage from main.py::

        from src.auth_pipeline import run_auth_pipeline
        result = run_auth_pipeline()
        print(result)

    Returns:
        AuthResult with all intermediate values for logging or debugging.
    """
    # ------------------------------------------------------------------
    # Step 1 — Generate challenge
    # ------------------------------------------------------------------
    challenge = generate_challenge()
    print(f"\n[Pipeline] Challenge: {challenge_to_string(challenge)}")

    # ------------------------------------------------------------------
    # Step 2 — Display challenge on OLED
    # ------------------------------------------------------------------
    try:
            show_text("Say the digits:")
            import time
            time.sleep(0.8)  # brief pause so user reads the prompt
            show_challenge(challenge)
    except Exception as e:
            print(f"[Pipeline] OLED skipped: {e}")
    #show_text("Say the digits:")
    #import time; time.sleep(0.8)   # brief pause so user reads the prompt
    #show_challenge(challenge)
    #print("[Pipeline] Challenge displayed on OLED.")

    # ------------------------------------------------------------------
    # Step 3 — Record audio
    # ------------------------------------------------------------------
    wav_path = record_audio()

    # ------------------------------------------------------------------
    # Step 4 — Digit recognition
    # ------------------------------------------------------------------
    spoken_digits = recognize_digits(wav_path)
    digits_match  = (spoken_digits == challenge)
    print(
        f"[Pipeline] Spoken: {spoken_digits}  |  "
        f"Expected: {challenge}  |  Match: {digits_match}"
    )

    # ------------------------------------------------------------------
    # Step 5 — Speaker verification
    # ------------------------------------------------------------------
    speaker_granted, similarity = verify_speaker(wav_path)

    # ------------------------------------------------------------------
    # Step 6 — Final decision: BOTH checks must pass
    # ------------------------------------------------------------------
    granted = digits_match and speaker_granted

    # ------------------------------------------------------------------
    # Step 7 — Relay / LED feedback
    # ------------------------------------------------------------------
    if granted:
        unlock_door()   # energises relay for UNLOCK_DURATION_SECONDS, then relocks
    else:
        deny_feedback() # flashes red LED 3×

    return AuthResult(
        challenge        = challenge,
        spoken_digits    = spoken_digits,
        digits_match     = digits_match,
        speaker_granted  = speaker_granted,
        similarity_score = similarity,
        granted          = granted,
    )
