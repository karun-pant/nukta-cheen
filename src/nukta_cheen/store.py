"""Persist paper text, understanding, and the tutor thread as separate records."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from nukta_cheen.convert import pdf_to_markdown
from nukta_cheen.paths import data_dir, write_private


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def paper_id_for(pdf_path: Path) -> str:
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()[:12]
    stem = "".join(ch if ch.isalnum() else "-" for ch in pdf_path.stem).strip("-").lower()
    return f"{stem or 'paper'}-{digest}"


@dataclass
class Session:
    paper_id: str
    source_pdf: str
    paper_markdown: str
    understanding: str
    tutor_thread: list[dict[str, str]]
    summary: str = ""
    prerequisites: list[dict[str, str]] = None  # type: ignore[assignment]
    sidebar_topic: str = ""
    sidebar_thread: list[dict[str, str]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.prerequisites is None:
            self.prerequisites = []
        if self.sidebar_thread is None:
            self.sidebar_thread = []

    @property
    def directory(self) -> Path:
        return data_dir() / "papers" / self.paper_id

    def save(self) -> None:
        folder = self.directory
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "paper.md").write_text(self.paper_markdown, encoding="utf-8")
        write_private(
            folder / "session.json",
            json.dumps(
                {
                    "paper_id": self.paper_id,
                    "source_pdf": self.source_pdf,
                    "understanding": self.understanding,
                    "tutor_thread": self.tutor_thread,
                    "summary": self.summary,
                    "prerequisites": self.prerequisites,
                    "sidebar_topic": self.sidebar_topic,
                    "sidebar_thread": self.sidebar_thread,
                    "updated_at": _now(),
                },
                indent=2,
            )
            + "\n",
        )
        write_private(data_dir() / "active.json", json.dumps({"paper_id": self.paper_id}) + "\n")


def load_session(paper_id: str) -> Session:
    folder = data_dir() / "papers" / paper_id
    session_path = folder / "session.json"
    paper_path = folder / "paper.md"
    if not session_path.is_file() or not paper_path.is_file():
        raise FileNotFoundError(f"No saved session for {paper_id}")
    payload = json.loads(session_path.read_text(encoding="utf-8"))
    return Session(
        paper_id=paper_id,
        source_pdf=payload.get("source_pdf", ""),
        paper_markdown=paper_path.read_text(encoding="utf-8"),
        understanding=payload.get("understanding", ""),
        tutor_thread=list(payload.get("tutor_thread", [])),
        summary=payload.get("summary", ""),
        prerequisites=list(payload.get("prerequisites", [])),
        sidebar_topic=payload.get("sidebar_topic", ""),
        sidebar_thread=list(payload.get("sidebar_thread", [])),
    )


def active_session() -> Session:
    active_path = data_dir() / "active.json"
    if not active_path.is_file():
        raise FileNotFoundError("No paper is loaded. Load a PDF first.")
    paper_id = json.loads(active_path.read_text(encoding="utf-8"))["paper_id"]
    return load_session(paper_id)


def open_paper(pdf_path: str | Path) -> Session:
    path = Path(pdf_path).expanduser().resolve()
    paper_id = paper_id_for(path)
    folder = data_dir() / "papers" / paper_id
    if (folder / "session.json").is_file() and (folder / "paper.md").is_file():
        session = load_session(paper_id)
        session.save()
        return session

    session = Session(
        paper_id=paper_id,
        source_pdf=str(path),
        paper_markdown=pdf_to_markdown(path),
        understanding="",
        tutor_thread=[],
    )
    session.save()
    return session


def append_tutor_turn(session: Session, question: str, answer: str) -> Session:
    session.tutor_thread.append({"role": "user", "content": question})
    session.tutor_thread.append({"role": "assistant", "content": answer})
    session.save()
    return session


def rewind_tutor_turn(session: Session) -> Session:
    if len(session.tutor_thread) < 2:
        raise ValueError("There is no tutor turn to rewind.")
    session.tutor_thread = session.tutor_thread[:-2]
    session.save()
    return session


def update_understanding(session: Session, note: str) -> Session:
    note = note.strip()
    if not note:
        raise ValueError("A note is required to update understanding.")
    if session.understanding.strip():
        session.understanding = session.understanding.rstrip() + "\n\n" + note
    else:
        session.understanding = note
    session.save()
    return session


def save_summary(session: Session, summary: str) -> Session:
    text = summary.strip()
    if not text:
        raise ValueError("Summary is empty.")
    session.summary = text
    session.save()
    return session


def paper_excerpt(session: Session, section: str = "") -> str:
    text = session.paper_markdown
    needle = section.strip()
    if not needle:
        return text
    lowered = text.lower()
    index = lowered.find(needle.lower())
    if index < 0:
        raise ValueError(f"Section not found: {section}")
    start = max(0, index - 200)
    end = min(len(text), index + max(len(needle), 1) + 4000)
    return text[start:end]
