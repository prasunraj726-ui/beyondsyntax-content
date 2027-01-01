"""Runtime settings. Override any of these with environment variables or a .env file."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"

# Model used to write lessons and platform packages.
MODEL = os.getenv("BS_MODEL", "claude-sonnet-5-5")
# Model used for the independent quality review (a stronger model is worth it here).
REVIEW_MODEL = os.getenv("BS_REVIEW_MODEL", "claude-opus-5-5")

PASS_THRESHOLD = int(os.getenv("BS_PASS_THRESHOLD", "80"))
MAX_REVISIONS = int(os.getenv("BS_MAX_REVISIONS", "2"))

def configured_handle():
    """Migrate the retired handle while older Actions settings still reference it."""
    handle = os.getenv("BS_INSTAGRAM_HANDLE", "").strip()
    if handle.lstrip("@").lower() == "beyondsyntaxandaibyrini":
        return "@cogni_syntax"
    return handle


BRAND = {
    "name": os.getenv("BS_BRAND_NAME", "Cognisyntax"),
    "handle": configured_handle() or "@cogni_syntax",
    "website": os.getenv("BS_WEBSITE_URL", "https://cognisyntax.example"),
    # Colours taken from the Cognisyntax infographic.
    "bg": "#0B1023",
    "panel": "#151B36",
    "ink": "#F5F6FB",
    "muted": "#A7ADC8",
    "accent": "#FF3D8B",   # pink
    "accent2": "#7B5CFF",  # purple
    "good": "#2BD67B",
    "warn": "#FFD43B",
}
