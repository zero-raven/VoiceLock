"""
main.py
-------
VoiceLock — MVP entry point.
"""

import argparse
import sys
import time

from src.oled_display import init_display, show_text, clear_display
from src.auth_pipeline import run_auth_pipeline
from src.speaker_verifier import enroll_user

BANNER = "VoiceLock"
VERSION = "1.0.0-MVP"


def startup_sequence():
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
    label = "GRANT" if granted else "DENY"

    print(f"\n{'='*40}")
    print(f"  RESULT: {label}")
    print(f"{'='*40}\n")

    try:
        show_text(label)
        time.sleep(2.0)
        clear_display()
    except Exception:
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="voicelock",
        description="VoiceLock: offline voice authentication smart lock",
    )

    parser.add_argument(
        "--enroll",
        action="store_true",
        help="Enroll owner and exit.",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    if args.enroll:
        print("[main] Enrollment mode selected.")

        try:
            enroll_user()
            print("[main] Enrollment complete.")
        except FileNotFoundError as exc:
            print(f"[main] ERROR: {exc}")
            sys.exit(1)

        return

    startup_sequence()

    print("[main] Starting authentication…")

    try:
        result = run_auth_pipeline()
    except FileNotFoundError as exc:
        print(f"\n[main] SETUP ERROR:\n{exc}")
        sys.exit(1)

    print(result)

    display_result(result.granted)

    sys.exit(0 if result.granted else 1)


if __name__ == "__main__":
    main()
