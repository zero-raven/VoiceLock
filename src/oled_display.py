"""
src/oled_display.py
-------------------
Thin wrapper around the Adafruit SSD1306 OLED library for VoiceLock.

Hardware: 128×64 pixel SSD1306 connected via I2C.
Library deps: adafruit-circuitpython-ssd1306, Pillow

All display logic lives here — no raw display calls anywhere else in the project.
"""

import yaml
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Load settings
# ---------------------------------------------------------------------------
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.yaml"

with open(_CONFIG_PATH, "r") as _f:
    _cfg = yaml.safe_load(_f)

_WIDTH    = _cfg["oled"]["width"]         # 128
_HEIGHT   = _cfg["oled"]["height"]        # 64
_I2C_ADDR = _cfg["oled"]["i2c_address"]  # 0x3C
_FONT_SIZE = _cfg["oled"]["font_size"]   # 16

# ---------------------------------------------------------------------------
# Module-level display handle (initialised by init_display)
# ---------------------------------------------------------------------------
_display: Optional[object] = None
_draw: Optional[object] = None
_image: Optional[object] = None


def init_display():
    """Initialise the SSD1306 OLED over I2C.

    Must be called once before any other display function.
    Raises ImportError with a helpful message if adafruit libs are missing.

    Returns:
        The adafruit_ssd1306.SSD1306_I2C instance.
    """
    global _display, _draw, _image

    try:
        import board
        import busio
        import adafruit_ssd1306
        from PIL import Image, ImageDraw, ImageFont  # noqa: F401 — verify Pillow available
    except ImportError as exc:
        raise ImportError(
            "OLED dependencies missing. Run:\n"
            "  pip install adafruit-circuitpython-ssd1306 Pillow\n"
            "  pip install adafruit-blinka"
        ) from exc

    i2c = busio.I2C(board.SCL, board.SDA)
    _display = adafruit_ssd1306.SSD1306_I2C(_WIDTH, _HEIGHT, i2c, addr=_I2C_ADDR)

    # Clear display on startup
    _display.fill(0)
    _display.show()

    print(f"[OLED] Initialised {_WIDTH}×{_HEIGHT} SSD1306 at I2C address {hex(_I2C_ADDR)}")
    return _display


def _get_font(size: int = _FONT_SIZE):
    """Try to load a TTF font; fall back to Pillow's built-in bitmap font."""
    from PIL import ImageFont
    try:
        # DejaVu is typically available on Raspberry Pi OS
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default()


def show_text(text: str, font_size: int = _FONT_SIZE):
    """Clear the display and render a single text string.

    Long lines are NOT auto-wrapped — keep text to ≤ 10 chars for 128px width at size 16.

    Args:
        text:      The string to display.
        font_size: Point size for the font (default from config).
    """
    global _display

    if _display is None:
        #raise RuntimeError("Display not initialised. Call init_display() first.")
        print("[OLED] Display not initialised.")
        return
    from PIL import Image, ImageDraw

    # Build image in RAM then blit to framebuffer
    image = Image.new("1", (_WIDTH, _HEIGHT), 0)
    draw  = ImageDraw.Draw(image)
    font  = _get_font(font_size)

    # Centre the text on screen
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (_WIDTH  - text_w) // 2
    y = (_HEIGHT - text_h) // 2

    draw.text((x, y), text, font=font, fill=255)

    _display.image(image)
    _display.show()


def show_challenge(digits: list):
    """Display the challenge digits prominently on the OLED.

    Digits are shown large and space-separated, e.g. ``"3  7  1"``.

    Args:
        digits: List of integers to display, e.g. [3, 7, 1].
    """
    # Space-separated digits for readability
    text = "  ".join(str(d) for d in digits)
    show_text(text, font_size=_FONT_SIZE)
    print(f"[OLED] Challenge displayed: {text}")


def clear_display():
    """Turn off all pixels on the OLED."""
    if _display is None:
        return
    _display.fill(0)
    _display.show()
