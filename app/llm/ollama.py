"""Ollama local LLM provider."""
import httpx

from ..config import OLLAMA_BASE_URL, OLLAMA_MODEL
from .base import LLMProvider


class OllamaProvider(LLMProvider):
    """Provider for local Ollama models."""

    def __init__(self) -> None:
        self.base_url = OLLAMA_BASE_URL.rstrip("/")
        self.model = OLLAMA_MODEL

    def complete(self, messages: list[dict[str, str]], **kwargs) -> str:
        model = kwargs.get("model", self.model)
        resp = httpx.post(
            f"{self.base_url}/api/chat",
            json={"model": model, "messages": messages, "stream": False},
            timeout=120.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "")
