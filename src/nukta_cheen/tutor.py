"""Answer a question or build a summary without changing saved understanding."""

from __future__ import annotations

from nukta_cheen.config import load_settings
from nukta_cheen.patterns import apply_feedback, observe_question, preferred_style, remember_summary_style
from nukta_cheen.prompt import summary_messages, tutor_messages
from nukta_cheen.providers.base import ProviderError
from nukta_cheen.providers.registry import get_provider
from nukta_cheen.store import Session, append_tutor_turn, save_summary


def _complete(messages: list[dict[str, str]]) -> str:
    settings = load_settings()
    provider = get_provider(settings["provider"])
    ready, detail = provider.ready()
    if not ready:
        raise ProviderError(detail)
    return provider.complete(messages, settings["model"])


def answer_question(session: Session, question: str) -> str:
    question = question.strip()
    if not question:
        raise ValueError("Question is empty.")
    understanding_before = session.understanding
    answer = _complete(tutor_messages(session, question))
    append_tutor_turn(session, question, answer)
    observe_question(question)
    if session.understanding != understanding_before:
        raise RuntimeError("Tutor answers must leave understanding unchanged.")
    return answer


def generate_summary(session: Session) -> str:
    understanding_before = session.understanding
    summary = _complete(summary_messages(session))
    save_summary(session, summary)
    remember_summary_style(preferred_style())
    if session.understanding != understanding_before:
        raise RuntimeError("Summaries must leave understanding unchanged.")
    return summary


def review_summary(feedback: str) -> dict:
    return apply_feedback(feedback)
