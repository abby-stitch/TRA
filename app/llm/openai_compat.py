"""OpenAI-compatible API provider (OpenAI, Azure, or compatible endpoints)."""
from openai import OpenAI

from ..config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
from .base import LLMProvider


class OpenAICompatProvider(LLMProvider):
    """Provider for OpenAI or compatible APIs."""

    def __init__(self) -> None:
        self._client = OpenAI(
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_BASE_URL.rstrip("/") if OPENAI_BASE_URL else None,
        )
        self.model = OPENAI_MODEL

    def complete(self, messages: list[dict[str, str]], **kwargs) -> str:
        resp = self._client.chat.completions.create(
            model=kwargs.get("model", self.model),
            messages=messages,
            temperature=kwargs.get("temperature", 0.7),
            max_tokens=kwargs.get("max_tokens", 1024),
        )
        return resp.choices[0].message.content or ""
