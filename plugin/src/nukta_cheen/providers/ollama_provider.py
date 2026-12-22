"""Local Ollama provider."""

from __future__ import annotations

import os

from nukta_cheen.providers.base import ProviderError


class OllamaProvider:
    name = "ollama"

    def __init__(self) -> None:
        self.host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

    def _client(self):
        from ollama import Client

        return Client(host=self.host)

    def ready(self) -> tuple[bool, str]:
        try:
            models = self.list_models()
        except Exception:
            return False, "Ollama is not running. Install Ollama, start it, and pull a model such as qwen3-vl:8b."
        if not models:
            return False, "Ollama is running, but no model is pulled. Run: ollama pull qwen3-vl:8b"
        return True, "Ollama is ready."

    def list_models(self) -> list[str]:
        response = self._client().list()
        models = response.get("models", []) if isinstance(response, dict) else getattr(response, "models", [])
        names = []
        for model in models:
            if isinstance(model, dict):
                names.append(model.get("model") or model.get("name") or "")
            else:
                names.append(getattr(model, "model", None) or getattr(model, "name", "") or "")
        return [name for name in names if name]

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        try:
            response = self._client().chat(
                model=model,
                messages=messages,
                options={"num_ctx": int(os.environ.get("NUKTA_CONTEXT", "64000"))},
            )
        except Exception as exc:
            raise ProviderError(f"Ollama request failed: {exc}") from exc
        if isinstance(response, dict):
            return response["message"]["content"]
        return response.message.content
