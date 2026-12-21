"""Choose the active model provider."""

from __future__ import annotations

from nukta_cheen.config import load_settings
from nukta_cheen.providers.anthropic_provider import AnthropicProvider
from nukta_cheen.providers.base import Provider
from nukta_cheen.providers.chatgpt import ChatGPTProvider
from nukta_cheen.providers.fake import FakeProvider
from nukta_cheen.providers.ollama_provider import OllamaProvider
from nukta_cheen.providers.openai_provider import CompatibleProvider, OpenAIProvider

PROVIDERS = {
    "ollama": OllamaProvider,
    "chatgpt": ChatGPTProvider,
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "compatible": CompatibleProvider,
    "fake": FakeProvider,
}


def provider_names() -> list[str]:
    return list(PROVIDERS)


def get_provider(name: str | None = None) -> Provider:
    settings = load_settings()
    chosen = (name or settings["provider"]).strip().lower()
    factory = PROVIDERS.get(chosen)
    if factory is None:
        known = ", ".join(provider_names())
        raise ValueError(f"Unknown provider {chosen!r}. Choose one of: {known}")
    return factory()
