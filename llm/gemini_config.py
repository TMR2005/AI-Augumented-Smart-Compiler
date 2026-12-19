"""Read the Gemini credential without changing the process environment."""
import os
from pathlib import Path


def get_api_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    local = Path(__file__).resolve().parents[1] / ".env.local"
    if local.is_file():
        for line in local.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                return value.strip()
    return ""
