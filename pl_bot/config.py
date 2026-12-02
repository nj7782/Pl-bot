from __future__ import annotations

import os

# Prefer env vars — never hardcode API keys in source.
DEFAULT_MODEL = os.getenv("PLBOT_MODEL", "gemini-3.5-flash-lite")
MAX_CONTEXT_CHARS = int(os.getenv("PLBOT_MAX_CONTEXT_CHARS", "120000"))


def get_api_key() -> str | None:
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
