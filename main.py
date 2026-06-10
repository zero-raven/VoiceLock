"""
main.py
-------
VoiceLock — MVP entry point.

Initialises hardware, then runs a single authentication attempt.
All logic lives in src/ modules — main.py is intentionally kept thin.

Usage:
    python main.py                  # single auth attempt
    python main.py --enroll         # enroll owner (run once before first use)
"""

import argparse
import atexit
import sys
import time

from src.oled_display  import init_display, show_text, clear_display
from src.auth_pipeline import run_auth_pipeline
from src.speaker_verifier import enroll_user
from src.lock_controller  import setup_gpio, cleanup_gpio


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BANNER = "VoiceLock"
VERSION = "1.0.0-MVP"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def startup_sequence():
    """Initialise GPIO, OLED and display boot message."""
    # GPIO must be ready before any relay / LED calls
    try:
        setup_gpio()
    except Exception as exc:
        print(f"[main] GPIO unavailable: {exc}")

    atexit.register(cleanup_gpio)  # always clean up on exit

    print(f"\n{'='*40}")
    print(f"  {BANNER} v{VERSION}")
    print(f"{'='*40}\n")

    try:
        init_display()
        print("[main] OLED initialized.")

        show_text(BANNER)
        time.sleep(1.5)
        show_text("Ready")

    except Exception as exc:
        print(f"[main] OLED unavailable: {exc}")
        print("[main] Continuing without display.")

def display_result(granted: bool):
    """Show GRANT / DENY on the OLED and print to stdout."""
    label = "GRANT" if granted else "DENY"
    print(f"\n{'='*40}")
    print(f"  RESULT: {label}")
    print(f"{'='*40}\n")

    try:
        show_text(label)
        time.sleep(2.0)
        clear_display()
    except Exception:
        pass  # OLED unavailable in dev mode


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="voicelock",
        description="VoiceLock: offline voice authentication smart lock",
    )
    parser.add_argument(
        "--enroll",
        action="store_true",
        help="Enroll the owner from WAV files in data/enrollment_wavs/ and exit.",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    args = parse_args()

    # -- Enrollment mode ---------------------------------------------------
    if args.enroll:
        print("[main] Enrollment mode selected.")
        try:
            enroll_user()
            print("[main] Enrollment complete.")
        except FileNotFoundError as exc:
            print(f"[main] ERROR: {exc}")
            sys.exit(1)
        return

    # -- Authentication mode -----------------------------------------------
    startup_sequence()

    print("[main] Starting authentication…")
    try:
        result = run_auth_pipeline()
    except FileNotFoundError as exc:
        # Missing model or embedding — give a clear message
        print(f"\n[main] SETUP ERROR:\n{exc}")
        sys.exit(1)

    # Print full result breakdown
    print(result)

    # Update OLED
    display_result(result.granted)

    # Exit code: 0 = granted, 1 = denied  (useful for scripting)
    sys.exit(0 if result.granted else 1)


if __name__ == "__main__":
    main()
