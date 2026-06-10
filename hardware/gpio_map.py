"""
hardware/gpio_map.py
--------------------
GPIO BCM pin assignments for VoiceLock hardware.

All numbers refer to BCM (Broadcom) GPIO numbering, NOT physical board pins.
Import this module wherever hardware pin numbers are needed — never hardcode
pin numbers elsewhere in the project.
"""

# --- Output Pins ---
RELAY_PIN     = 27   # Controls the door lock relay (HIGH = unlock)
GREEN_LED_PIN = 17   # Green LED: authentication granted
RED_LED_PIN   = 22   # Red LED: authentication denied
BUZZER_PIN    = 23   # Passive buzzer for audio feedback

# --- Input Pins ---
BUTTON_PIN    = 24   # Momentary push-button to trigger authentication

# --- I2C (OLED SSD1306) ---
# I2C uses standard SDA (GPIO 2) and SCL (GPIO 3) — managed by the OS,
# no explicit pin constants needed here.

# --- UART / Serial (reserved for future expansion) ---
# UART_TX = 14
# UART_RX = 15
