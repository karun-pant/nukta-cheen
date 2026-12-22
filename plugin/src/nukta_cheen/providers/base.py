"""Shared provider contract."""

from __future__ import annotations

from typing import Protocol


class ProviderError(RuntimeError):
    """Raised when a model provider cannot answer."""


class Provider(Protocol):
    name: str

    def ready(self) -> tuple[bool, str]:
        """Return whether the provider can be called, and the missing step if not."""

    def list_models(self) -> list[str]:
        """Return model names the current credentials can use."""

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        """Return the assistant text for a chat."""
