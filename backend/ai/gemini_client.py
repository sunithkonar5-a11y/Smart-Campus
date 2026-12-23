"""Server-side Google Gemini API client (API key never leaves backend)."""
from __future__ import annotations

import logging
from typing import Optional

import httpx

from backend.config import settings

logger = logging.getLogger("smartcampus.ai.gemini")


def generate_gemini_response(prompt: str) -> Optional[str]:
    """
    Call the Google Gemini REST API with the configured server-side API key.
    Returns generated text or None if no key is configured or request fails.
    """
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        return None

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 450,
        },
    }

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(url, params={"key": api_key}, json=payload)
            if resp.status_code != 200:
                logger.warning("Gemini API returned HTTP %s", resp.status_code)
                return None
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(part.get("text", "") for part in parts).strip()
            return text or None
    except Exception as exc:  # pragma: no cover - network failure path
        logger.warning("Gemini API request failed: %s", exc)
        return None
