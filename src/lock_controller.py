"""
src/lock_controller.py
----------------------
GPIO relay control for the VoiceLock door mechanism.

STUB — MVP does NOT activate any relay.  Relay control is implemented here
but NOT called from main.py or auth_pipeline.py in this version.

To enable: import and call unlock_door() / lock_door() from auth_pipeline.py
after a GRANT decision.

Hardware:
  - Relay IN pin : GPIO 17 (BCM) — see hardware/gpio_map.py
  - HIGH  → energise relay coil → unlock
  - LOW   → de-energise          → lock

Depends on: RPi.GPIO (Raspberry Pi only)
"""

import time
from hardware.gpio_map import RELAY_PIN, GREEN_LED_PIN, RED_LED_PIN

# Duration the relay stays open (seconds)
UNLOCK_DURATION_SECONDS = 5


def setup_gpio():
    """Configure all output GPIO pins.

    Call once at startup when relay control is enabled.
    Safe to call on non-Pi hardware — it will raise ImportError which
    the caller should catch.
    """
    import RPi.GPIO as GPIO  # type: ignore  (not available on dev machines)
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    GPIO.setup(RELAY_PIN,     GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(GREEN_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
    GPIO.setup(RED_LED_PIN,   GPIO.OUT, initial=GPIO.LOW)
    print("[Lock] GPIO configured.")


def unlock_door(duration: float = UNLOCK_DURATION_SECONDS):
    """Energise relay to unlock the door for *duration* seconds.

    Activates the green LED during the unlock period, then relocks.
    """
    try:
        import RPi.GPIO as GPIO  # type: ignore
    except ImportError:
        print("[Lock] RPi.GPIO not available — skipping relay (dev mode).")
        return

    print(f"[Lock] UNLOCKING for {duration}s …")
    GPIO.output(RELAY_PIN,     GPIO.LOW)
    GPIO.output(GREEN_LED_PIN, GPIO.HIGH)
    GPIO.output(RED_LED_PIN,   GPIO.LOW)

    time.sleep(duration)
    _lock()


def deny_feedback():
    """Flash the red LED briefly to signal a DENY result (no relay action)."""
    try:
        import RPi.GPIO as GPIO  # type: ignore
    except ImportError:
        print("[Lock] RPi.GPIO not available — skipping LED (dev mode).")
        return

    for _ in range(3):
        GPIO.output(RED_LED_PIN, GPIO.HIGH)
        time.sleep(0.2)
        GPIO.output(RED_LED_PIN, GPIO.LOW)
        time.sleep(0.2)


def _lock():
    """Return relay to locked state and turn off all LEDs."""
    try:
        import RPi.GPIO as GPIO  # type: ignore
    except ImportError:
        return
    GPIO.output(RELAY_PIN,     GPIO.HIGH)
    GPIO.output(GREEN_LED_PIN, GPIO.LOW)
    GPIO.output(RED_LED_PIN,   GPIO.LOW)
    print("[Lock] Door locked.")


def cleanup_gpio():
    """Release all GPIO resources.  Call on program exit."""
    try:
        import RPi.GPIO as GPIO  # type: ignore
        GPIO.cleanup()
        print("[Lock] GPIO cleaned up.")
    except ImportError:
        pass
