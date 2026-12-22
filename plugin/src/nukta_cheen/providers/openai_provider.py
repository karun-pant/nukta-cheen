"""OpenAI API-key and OpenAI-compatible providers."""

from __future__ import annotations

from nukta_cheen.config import load_keys, load_settings
from nukta_cheen.providers.base import ProviderError


def split_messages(messages: list[dict[str, str]]) -> tuple[str, list[dict[str, str]]]:
    system = ""
    rest: list[dict[str, str]] = []
    for message in messages:
        if message["role"] == "system" and not system:
            system = message["content"]
        else:
            rest.append(message)
    return system, rest


def complete_responses(client, model: str, messages: list[dict[str, str]]) -> str:
    system, rest = split_messages(messages)
    payload = {
        "model": model,
        "input": rest,
        "store": False,
        "stream": True,
    }
    if system:
        payload["instructions"] = system

    chunks: list[str] = []
    completed = False
    with client.responses.create(**payload) as stream:
        for event in stream:
            if event.type == "response.output_text.delta":
                chunks.append(event.delta)
            elif event.type == "response.failed":
                error = event.response.error
                code = error.code if error else "unknown_error"
                raise ProviderError(f"Model request failed: {code}")
            elif event.type == "response.completed":
                completed = True
    if not completed:
        raise ProviderError("Model stream ended before the response completed.")
    return "".join(chunks).strip()


class OpenAIProvider:
    name = "openai"

    def ready(self) -> tuple[bool, str]:
        if not load_keys()["openai"]:
            return False, "Set an OpenAI API key with /key openai <key>, or export OPENAI_API_KEY."
        return True, "OpenAI API key is set."

    def list_models(self) -> list[str]:
        from openai import OpenAI

        client = OpenAI(api_key=load_keys()["openai"])
        return [model.id for model in client.models.list().data]

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        from openai import OpenAI

        client = OpenAI(api_key=load_keys()["openai"], max_retries=0)
        try:
            return complete_responses(client, model, messages)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(f"OpenAI request failed: {exc}") from exc


class CompatibleProvider:
    name = "compatible"

    def ready(self) -> tuple[bool, str]:
        settings = load_settings()
        if not settings.get("compatible_base_url"):
            return False, "Set a compatible base URL with /key compatible <base-url> <key>."
        if not load_keys()["compatible"]:
            return False, "Set a compatible API key with /key compatible <base-url> <key>."
        return True, "Compatible endpoint is set."

    def list_models(self) -> list[str]:
        from openai import OpenAI

        settings = load_settings()
        client = OpenAI(api_key=load_keys()["compatible"], base_url=settings["compatible_base_url"])
        return [model.id for model in client.models.list().data]

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        from openai import OpenAI

        settings = load_settings()
        client = OpenAI(
            api_key=load_keys()["compatible"],
            base_url=settings["compatible_base_url"],
            max_retries=0,
        )
        try:
            system, rest = split_messages(messages)
            chat_messages = ([{"role": "system", "content": system}] if system else []) + rest
            response = client.chat.completions.create(model=model, messages=chat_messages)
            content = response.choices[0].message.content or ""
            return content.strip()
        except Exception as exc:
            raise ProviderError(f"Compatible endpoint request failed: {exc}") from exc
