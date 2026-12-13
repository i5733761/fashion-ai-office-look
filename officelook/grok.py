"""Optional Grok (xAI) integration for OfficeLook AI.

If ``XAI_API_KEY`` or ``GROK_API_KEY`` is set in the environment, the app can
ask Grok for natural-language styling advice on top of the local rule engine.
Without a key the app runs in a clearly labelled local demo mode and never
pretends Grok was used. Keys are read from the environment only; nothing is
hardcoded or stored.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

API_URL = "https://api.x.ai/v1/chat/completions"
DEFAULT_MODEL = "grok-4"


def grok_api_key() -> str | None:
    return os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY") or None


def grok_available() -> bool:
    return grok_api_key() is not None


def get_grok_advice(payload: dict[str, Any], result: dict[str, Any], timeout: float = 20.0) -> str | None:
    """Return Grok styling advice, or None when no key is set / call fails."""
    key = grok_api_key()
    if not key:
        return None
    model = os.environ.get("GROK_MODEL", DEFAULT_MODEL)
    prompt = (
        "You are a Korean styling assistant for a university undergraduate "
        "researcher preparing outfits from lab days to interviews. "
        "Given the outfit input and the local scoring result below, reply in "
        "Korean with at most five short, concrete styling tips. Do not invent "
        "prices or brands.\n\n"
        f"Input: {json.dumps(payload, ensure_ascii=False)}\n"
        f"Local result: {json.dumps(result, ensure_ascii=False)}"
    )
    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "Reply in Korean. Be concrete and brief."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
    }).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
    try:
        text = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError):
        return None
    return text or None
