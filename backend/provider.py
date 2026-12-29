from __future__ import annotations

import os

import httpx

API_URL = "https://api.openai.com/v1/chat/completions"


class ProviderNotConfigured(RuntimeError):
    """Raised when the server has no provider credential."""


class ProviderUnavailable(RuntimeError):
    """Raised when the upstream provider cannot return a usable answer."""


async def generate_reply(message: str, language: str = "en-IN") -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ProviderNotConfigured("The AI provider is not configured.")

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are JARVIS, a calm, capable, honest personal assistant. "
                    "Be helpful and concise. Never claim to have performed an action "
                    "unless a connected tool confirms it. Ask for confirmation before "
                    "external side effects. Reply in the user's selected language "
                    "when possible. Selected language: " + language
                ),
            },
            {"role": "user", "content": message},
        ],
        "temperature": 0.6,
    }

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
            response = await client.post(
                API_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            answer = data["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                raise ProviderUnavailable("The AI provider returned an empty answer.")
            return answer.strip()
    except ProviderUnavailable:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ProviderUnavailable("The AI provider request failed.") from exc
