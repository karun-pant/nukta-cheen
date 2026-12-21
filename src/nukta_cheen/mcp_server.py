"""MCP tools so a host agent can tutor with its own model."""

from __future__ import annotations

from mcp.server import MCPServer

from nukta_cheen.patterns import apply_feedback, observe_question, preferred_style, remember_summary_style, summarize_patterns
from nukta_cheen.prompt import reading_context, summary_messages
from nukta_cheen.store import (
    active_session,
    append_tutor_turn,
    open_paper,
    paper_excerpt,
    save_summary,
    update_understanding,
)

mcp = MCPServer("nukta_cheen")


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def load_paper(path: str) -> str:
    """Convert a PDF and open or resume its reading session. Does not change saved understanding."""
    session = open_paper(path)
    return (
        f"Loaded {session.paper_id}.\n"
        "Generate a reading summary from the paper and the current patterns, "
        "then ask the reader for feedback on that summary.\n\n"
        + summary_messages(session)[1]["content"]
        + "\n\n"
        + reading_context(session)
    )


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def get_reading_context(section: str = "") -> str:
    """Return paper text or one section, plus saved understanding, patterns, and recent tutor turns."""
    session = active_session()
    excerpt = paper_excerpt(session, section)
    recent = session.tutor_thread[-6:]
    recent_text = "\n".join(f"{item['role']}: {item['content']}" for item in recent) or "No tutor turns yet."
    summary = session.summary or "No summary generated yet."
    return "\n\n".join(
        [
            reading_context(session, excerpt),
            "<summary>\n" + summary + "\n</summary>",
            "<recent_tutor_turns>\n" + recent_text + "\n</recent_tutor_turns>",
        ]
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def save_reading_summary(summary: str) -> str:
    """Save the summary written for this paper. This does not change saved understanding."""
    session = active_session()
    understanding_before = session.understanding
    save_summary(session, summary)
    remember_summary_style(preferred_style())
    if session.understanding != understanding_before:
        raise RuntimeError("Saving a summary must leave understanding unchanged.")
    return "Summary saved. Ask the reader what should change next time, then call record_summary_feedback."


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def record_summary_feedback(feedback: str) -> str:
    """Update explanation patterns from the reader's review of the summary."""
    apply_feedback(feedback)
    return summarize_patterns()


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def record_tutor_turn(question: str, answer: str) -> str:
    """Save a question and answer on the tutor thread and update patterns. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    append_tutor_turn(session, question, answer)
    observe_question(question)
    if session.understanding != understanding_before:
        raise RuntimeError("Tutor turns must leave understanding unchanged.")
    return "Tutor turn saved. Understanding was left unchanged."


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def show_understanding() -> str:
    """Show the saved understanding for the active paper."""
    session = active_session()
    return session.understanding or "No saved understanding yet."


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def show_patterns() -> str:
    """Show the learned explanation patterns."""
    return summarize_patterns()


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def update_paper_understanding(note: str) -> str:
    """Save a note into the paper understanding. Call this only when the reader asks to update understanding."""
    session = active_session()
    update_understanding(session, note)
    return session.understanding


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
