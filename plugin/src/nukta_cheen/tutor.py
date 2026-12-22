"""Answer a question or build a summary without changing saved understanding."""

from __future__ import annotations

from nukta_cheen.config import load_settings
from nukta_cheen.patterns import apply_feedback, observe_question, preferred_style, remember_summary_style
from nukta_cheen.prompt import (
    check_question_messages,
    check_review_messages,
    walk_messages,
    pass3_messages,
    summary_messages,
    tutor_messages,
)
from nukta_cheen.providers.base import ProviderError
from nukta_cheen.providers.registry import get_provider
from nukta_cheen.store import (
    Session,
    advance_section_check,
    append_tutor_turn,
    propose_nugget,
    advance_walk_step,
    current_walk_step,
    save_pass1_note,
    save_summary,
    start_section_check,
)


def _complete(messages: list[dict[str, str]]) -> str:
    settings = load_settings()
    provider = get_provider(settings["provider"])
    ready, detail = provider.ready()
    if not ready:
        raise ProviderError(detail)
    return provider.complete(messages, settings["model"])


def _unchanged(session: Session, understanding_before: str, action: str) -> None:
    if session.understanding != understanding_before:
        raise RuntimeError(f"{action} must leave understanding unchanged.")


def answer_question(session: Session, question: str) -> str:
    question = question.strip()
    if not question:
        raise ValueError("Question is empty.")
    understanding_before = session.understanding
    answer = _complete(tutor_messages(session, question))
    append_tutor_turn(session, question, answer)
    observe_question(question)
    _unchanged(session, understanding_before, "Tutor answers")
    return answer


def generate_summary(session: Session) -> str:
    understanding_before = session.understanding
    summary = _complete(summary_messages(session))
    save_summary(session, summary)
    remember_summary_style(preferred_style())
    _unchanged(session, understanding_before, "Summaries")
    return summary


def generate_pass1(session: Session) -> str:
    return generate_walk_step(session)


def generate_walk_step(session: Session) -> str:
    understanding_before = session.understanding
    note = _complete(walk_messages(session))
    if session.walk_index == 0:
        save_pass1_note(session, note)
    else:
        append_tutor_turn(session, current_walk_step(session) or "Continue the reading.", note)
    _unchanged(session, understanding_before, "Reading steps")
    return note


def advance_reading(session: Session) -> str:
    understanding_before = session.understanding
    advance_walk_step(session)
    _unchanged(session, understanding_before, "Advancing the reading step")
    return generate_walk_step(session)


def begin_section_check(session: Session, section: str) -> str:
    understanding_before = session.understanding
    start_section_check(session, section)
    question = _complete(check_question_messages(session))
    session.check_question = question
    session.save()
    append_tutor_turn(session, f"I have read {section}.", question)
    _unchanged(session, understanding_before, "Guided checks")
    return question


def review_check_answer(session: Session, answer: str) -> str:
    text = answer.strip()
    if not text:
        raise ValueError("A check answer is required.")
    if not session.check_question:
        raise ValueError("There is no guided check waiting for an answer.")
    understanding_before = session.understanding
    review = _complete(check_review_messages(session, text))
    append_tutor_turn(session, text, review)
    observe_question(text)
    advance_section_check(session)
    if session.check_question:
        follow = _complete(check_question_messages(session))
        session.check_question = follow
        session.save()
        review = review.rstrip() + "\n\n" + follow
    _unchanged(session, understanding_before, "Guided checks")
    return review


def review_rebuild(session: Session, reconstruction: str = "") -> str:
    understanding_before = session.understanding
    session.pass_name = "pass3"
    session.save()
    review = _complete(pass3_messages(session, reconstruction))
    append_tutor_turn(session, reconstruction.strip() or "Help me rebuild this paper.", review)
    for line in review.splitlines():
        stripped = line.strip()
        if not stripped.lower().startswith("nugget:"):
            continue
        body = stripped.split(":", 1)[1].strip()
        claim, separator, source = body.partition(" Source: ")
        propose_nugget(session, claim.strip().rstrip("."), source.strip().rstrip(".") if separator else "")
    _unchanged(session, understanding_before, "Pass 3 reviews")
    return review


def review_summary(feedback: str) -> dict:
    return apply_feedback(feedback)
