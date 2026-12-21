"""Deterministic provider for local checks."""

from __future__ import annotations


class FakeProvider:
    name = "fake"

    def ready(self) -> tuple[bool, str]:
        return True, "Fake provider is ready."

    def list_models(self) -> list[str]:
        return ["fake"]

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        question = ""
        for message in reversed(messages):
            if message["role"] == "user":
                question = message["content"]
                break
        if question.startswith("Generate a reading summary"):
            return "Reading summary shaped by the current patterns."
        return f"Tutor answer for: {question}"
