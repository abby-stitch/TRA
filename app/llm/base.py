"""Base LLM interface and provider factory."""
from abc import ABC, abstractmethod
from typing import Any

from ..config import LLM_PROVIDER


class LLMProvider(ABC):
    """Abstract base for LLM providers."""

    @abstractmethod
    def complete(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Return model completion for given messages."""
        pass


def get_provider() -> LLMProvider:
    """Return the configured LLM provider."""
    if LLM_PROVIDER == "ollama":
        from .ollama import OllamaProvider
        return OllamaProvider()
    else:
        from .openai_compat import OpenAICompatProvider
        return OpenAICompatProvider()
