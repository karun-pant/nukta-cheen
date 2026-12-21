"""Build tutor and summary prompts from the paper, understanding, and patterns."""

from __future__ import annotations

from pathlib import Path

from nukta_cheen.patterns import summarize_patterns
from nukta_cheen.store import Session, current_walk_step, format_pass_state, paper_excerpt


def tutor_instructions() -> str:
    repo_prompt = Path(__file__).resolve().parents[2] / "prompts" / "tutor.md"
    if repo_prompt.is_file():
        return repo_prompt.read_text(encoding="utf-8").strip()
    return Path(__file__).with_name("tutor_prompt.md").read_text(encoding="utf-8").strip()


def reading_context(session: Session, paper_text: str | None = None) -> str:
    understanding = session.understanding.strip() or "No saved understanding yet."
    return "\n\n".join(
        [
            tutor_instructions(),
            "<paper>\n" + (paper_text if paper_text is not None else session.paper_markdown) + "\n</paper>",
            "<understanding>\n" + understanding + "\n</understanding>",
            "<pass_state>\n" + format_pass_state(session) + "\n</pass_state>",
            "<patterns>\n" + summarize_patterns() + "\n</patterns>",
        ]
    )


def tutor_messages(session: Session, question: str) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": reading_context(session)}]
    messages.extend(session.tutor_thread)
    messages.append({"role": "user", "content": question})
    return messages


def summary_messages(session: Session) -> list[dict[str, str]]:
    request = (
        "Generate a reading summary of this paper for this reader. "
        "Use the paper, the saved understanding, and the explanation patterns. "
        "Shape the summary around those patterns. "
        "Keep it focused enough to start reading. "
        "Do not treat this summary as a change to the saved understanding. "
        "End by asking what should change in the next summary."
    )
    return [
        {"role": "system", "content": reading_context(session)},
        {"role": "user", "content": request},
    ]


def walk_messages(session: Session) -> list[dict[str, str]]:
    step = current_walk_step(session)
    if not step:
        request = (
            "The step-by-step walk is complete. "
            "Wait for the reader's question. "
            "Give a summary only if the reader asks for one. "
            "Do not treat this reply as a change to the saved understanding."
        )
    elif session.walk_index == 0:
        request = (
            "Answer only this first question: What is this paper? "
            "Say what the paper is: title, authors, venue, and the kind of paper. "
            "Keep it short. Quote the paper where it helps. "
            "A prerequisite is prior knowledge needed before starting to read or understand the paper. "
            "It is not the topic the paper talks about, and it is not a term the paper itself defines. "
            "List prerequisites only if they are needed, or if the paper explicitly says so. "
            "If you list them, give each one a concise explainer and ask whether the reader knows them, or needs help with them first. "
            "If none are needed, do not invent a list. "
            "Do not explain the rest of the paper yet. "
            "Do not rank other papers. Do not give a summary unless asked. "
            "End with: Got it? Have questions? Or do we move ahead? "
            "Leave the next step unnamed, and leave the reading process unexplained. "
            "Do not treat this answer as a change to the saved understanding."
        )
    else:
        request = (
            f"Answer only the current reading step: {step} "
            "Stay with this step. Quote the paper and name the location. "
            "If a concept is needed, ask whether the reader knows it and wait. "
            "Look up the web or another paper only if the reader asked or said they do not understand. "
            "If this step does not apply, say so briefly. "
            "End with: Got it? Have questions? Or do we move ahead? "
            "Leave the next step unnamed, and leave the reading process unexplained. "
            "Do not treat this answer as a change to the saved understanding."
        )
    return [
        {"role": "system", "content": reading_context(session)},
        {"role": "user", "content": request},
    ]


def pass1_messages(session: Session) -> list[dict[str, str]]:
    return walk_messages(session)


def check_question_messages(session: Session) -> list[dict[str, str]]:
    request = (
        "Ask one check question about the section the reader has just read. "
        f"The section is: {session.current_section or 'the current section'}. "
        f"The ladder question is: {session.check_question or 'What is the problem?'} "
        "Ask only that question. Do not summarize the section first. "
        "Do not treat this question as a change to the saved understanding."
    )
    excerpt = paper_excerpt(session, session.current_section) if session.current_section else session.paper_markdown
    return [
        {"role": "system", "content": reading_context(session, excerpt)},
        {"role": "user", "content": request},
    ]


def check_review_messages(session: Session, answer: str) -> list[dict[str, str]]:
    request = (
        "Check the reader's answer against the paper. "
        f"The section is: {session.current_section or 'the current section'}. "
        f"The check question was: {session.check_question}. "
        f"The reader's answer is: {answer.strip()} "
        "Quote the supporting passage and name its location. "
        "Say what the reader got right and what is missing. "
        "Do not treat this review as a change to the saved understanding."
    )
    excerpt = paper_excerpt(session, session.current_section) if session.current_section else session.paper_markdown
    return [
        {"role": "system", "content": reading_context(session, excerpt)},
        *session.tutor_thread[-4:],
        {"role": "user", "content": request},
    ]


def pass3_messages(session: Session, reconstruction: str = "") -> list[dict[str, str]]:
    rebuilt = reconstruction.strip() or "The reader has not written a reconstruction yet."
    request = (
        "Help the reader rebuild this paper. "
        f"The reader's reconstruction is: {rebuilt} "
        "List what was left out, what was added, and which assumptions went unchallenged. "
        "Propose nuggets, each tied to a source location. "
        "Do not treat this review or those nuggets as a change to the saved understanding."
    )
    return [
        {"role": "system", "content": reading_context(session)},
        {"role": "user", "content": request},
    ]
