"""Settings, read from the environment with pilot defaults.

Model versions are pinned here, as the spec requires.
"""

import os

VISION_MODEL = os.environ.get("WS_VISION_MODEL", "claude-opus-5-5")
VISION_EFFORT = os.environ.get("WS_VISION_EFFORT", "low")
VISION_TIMEOUT_SECONDS = float(os.environ.get("WS_VISION_TIMEOUT_SECONDS", "15"))
MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_ITEMS_PER_PILE = 20
PHOTO_TYPES = ("image/jpeg", "image/png", "image/webp")
MATCH_MODEL = os.environ.get("WS_MATCH_MODEL", "claude-opus-5-5")
MATCH_EFFORT = os.environ.get("WS_MATCH_EFFORT", "low")
MATCH_TIMEOUT_SECONDS = float(os.environ.get("WS_MATCH_TIMEOUT_SECONDS", "8"))
# Card text translation: a small, fast model is plenty for short sentences.
TRANSLATE_MODEL = os.environ.get("WS_TRANSLATE_MODEL", "claude-haiku-5-5")
TRANSLATE_EFFORT = os.environ.get("WS_TRANSLATE_EFFORT", "low")
TRANSLATE_TIMEOUT_SECONDS = float(os.environ.get("WS_TRANSLATE_TIMEOUT_SECONDS", "10"))
# Listing writer: short text, so the small model again.
LISTING_MODEL = os.environ.get("WS_LISTING_MODEL", "claude-haiku-5-5")
LISTING_EFFORT = os.environ.get("WS_LISTING_EFFORT", "low")
LISTING_TIMEOUT_SECONDS = float(os.environ.get("WS_LISTING_TIMEOUT_SECONDS", "12"))
