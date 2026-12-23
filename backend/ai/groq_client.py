"""Server-side Groq API client (keeps GROQ_API_KEY strictly on the backend)."""
import logging

import httpx

from backend.config import settings

# logging.getLogger creates a named logger so warnings appear cleanly in server logs.
logger = logging.getLogger("smartcampus.ai.groq")

# Groq exposes an OpenAI-compatible Chat Completions REST endpoint.
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


def generate_groq_response(system_prompt: str, user_prompt: str) -> str:
    """
    Send a chat completion request to Groq using the configured model.

    Returns the assistant reply text as a string.
    Returns an empty string if GROQ_API_KEY is missing, if Groq returns an error,
    rate limit (HTTP 429), malformed JSON, or a network timeout.
    """
    # Read the API key from backend settings (loaded from backend/.env).
    api_key = settings.GROQ_API_KEY
    if not api_key:
        return ""

    # HTTP headers tell Groq we are sending JSON and authenticate with a Bearer token.
    headers = {
        "Authorization": "Bearer " + api_key,
        "Content-Type": "application/json",
    }

    # payload is a Python dictionary that httpx converts into a JSON request body.
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "reasoning_effort": "low",
        "max_completion_tokens": 1200,
        "temperature": 0.2,
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            response = client.post(GROQ_CHAT_URL, headers=headers, json=payload)

            if response.status_code == 429:
                logger.warning("Groq API rate limit hit (HTTP 429). Falling back to database reply.")
                return ""

            if response.status_code != 200:
                logger.warning("Groq API returned HTTP %s. Falling back to database reply.", response.status_code)
                return ""

            data = response.json()
            # Strictly verify response structure so malformed JSON never crashes or leaks repr text.
            if not isinstance(data, dict):
                logger.warning("Groq API returned a non-dict JSON body. Falling back.")
                return ""

            choices = data.get("choices")
            if not isinstance(choices, list) or len(choices) == 0:
                logger.warning("Groq API returned empty or invalid choices list. Falling back.")
                return ""

            first_choice = choices[0]
            if not isinstance(first_choice, dict):
                return ""

            finish_reason = first_choice.get("finish_reason")
            if finish_reason == "length":
                logger.warning("Groq response reached max_completion_tokens and may be truncated.")

            message = first_choice.get("message")
            if not isinstance(message, dict):
                return ""

            content = message.get("content")
            if not isinstance(content, str):
                logger.warning("Groq API returned non-string message content. Falling back.")
                return ""

            return content.strip()
    except Exception as error:
        logger.warning("Groq API request failed (%s). Falling back to database reply.", type(error).__name__)
        return ""
