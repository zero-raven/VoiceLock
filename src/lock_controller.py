"""
src/lock_controller.py
----------------------
Temporary relay workaround.

GPIO is only configured when a GRANT occurs.
After the unlock period, GPIO is immediately cleaned up.

This matches the behavior of the current relay module.
"""

import time

from hardware.gpio_map import (
    RELAY_PIN,
    GREEN_LED_PIN,
    RED_LED_PIN,
)

UNLOCK_DURATION_SECONDS = 5


def unlock_door(duration: float = UNLOCK_DURATION_SECONDS):
    try:
        import RPi.GPIO as GPIO
    except ImportError:
        print("[Lock] RPi.GPIO unavailable.")
        return

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    GPIO.setup(RELAY_PIN, GPIO.OUT)
    GPIO.setup(GREEN_LED_PIN, GPIO.OUT)
    GPIO.setup(RED_LED_PIN, GPIO.OUT)

    print(f"[Lock] UNLOCKING for {duration}s …")

    #
    # IMPORTANT:
    # If relay does not activate,
    # swap HIGH ↔ LOW below.
    #
    GPIO.output(RELAY_PIN, GPIO.HIGH)

    GPIO.output(GREEN_LED_PIN, GPIO.HIGH)
    GPIO.output(RED_LED_PIN, GPIO.LOW)

    time.sleep(duration)

    GPIO.cleanup()

    print("[Lock] GPIO released.")


def deny_feedback():
    try:
        import RPi.GPIO as GPIO
    except ImportError:
        return

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    GPIO.setup(RED_LED_PIN, GPIO.OUT)

    for _ in range(3):
        GPIO.output(RED_LED_PIN, GPIO.HIGH)
        time.sleep(0.2)

        GPIO.output(RED_LED_PIN, GPIO.LOW)
        time.sleep(0.2)

    GPIO.cleanup()
