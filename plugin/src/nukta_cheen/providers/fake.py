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
        if question.startswith("Answer only this first question"):
            return (
                "This paper is the tiny paper. The score is the dot product of query and key."
            )
        if question.startswith("Answer only the current reading step"):
            return "Reading step: the score compares query and key. Got it? Have questions? Or do we move ahead?"
        if question.startswith("The step-by-step walk is complete"):
            return "The reading walk is complete. Ask a question, or ask for a summary."
        if question.startswith("Ask one check question"):
            return "Check question: What does the score compute?"
        if question.startswith("Check the reader's answer"):
            return "Check review: the paper says the score is the dot product of query and key."
        if question.startswith("Help the reader rebuild"):
            return (
                "Pass 3 rebuild review.\n"
                "Nugget: The score is a dot product. Source: tiny paper."
            )
        return f"Tutor answer for: {question}"
