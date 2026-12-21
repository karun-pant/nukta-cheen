"""Build tutor and summary prompts from the paper, understanding, and patterns."""

from __future__ import annotations

from pathlib import Path

from nukta_cheen.patterns import summarize_patterns
from nukta_cheen.store import Session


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
