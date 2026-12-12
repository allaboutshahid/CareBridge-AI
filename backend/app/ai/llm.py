"""Reusable LLM service layer. Demo mode (no API key) never calls the network."""
import httpx

from app.core.config import settings


class LLMError(Exception):
    pass


def is_demo() -> bool:
    return not settings.llm_api_key.strip()


def complete(system: str, user: str, max_tokens: int = 900) -> str:
    """One request to the configured LLM. Only text goes in and out; the model has no tools or database access."""
    try:
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": settings.llm_api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": settings.llm_model, "max_tokens": max_tokens, "system": system,
                  "messages": [{"role": "user", "content": user}]},
            timeout=60,
        )
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
    except Exception as e:  # network, auth, quota, bad JSON: callers fall back to demo output
        raise LLMError("The AI service is unavailable") from e
