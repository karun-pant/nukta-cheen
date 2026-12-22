"""Anthropic API-key provider."""

from __future__ import annotations

from nukta_cheen.config import load_keys
from nukta_cheen.providers.base import ProviderError
from nukta_cheen.providers.openai_provider import split_messages


class AnthropicProvider:
    name = "anthropic"

    def ready(self) -> tuple[bool, str]:
        if not load_keys()["anthropic"]:
            return False, "Set an Anthropic API key with /key anthropic <key>, or export ANTHROPIC_API_KEY."
        return True, "Anthropic API key is set."

    def list_models(self) -> list[str]:
        from anthropic import Anthropic

        client = Anthropic(api_key=load_keys()["anthropic"])
        return [model.id for model in client.models.list().data]

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        from anthropic import Anthropic

        system, rest = split_messages(messages)
        client = Anthropic(api_key=load_keys()["anthropic"])
        try:
            response = client.messages.create(
                model=model,
                max_tokens=2048,
                system=system,
                messages=rest,
            )
        except Exception as exc:
            raise ProviderError(f"Anthropic request failed: {exc}") from exc
        parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
        return "\n".join(parts).strip()
