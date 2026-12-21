"""Persist paper text, understanding, and the tutor thread as separate records."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from nukta_cheen.convert import pdf_to_markdown
from nukta_cheen.paths import data_dir, write_private

PASS_NAMES = ("pass1", "pass2", "pass3")
BACKGROUND_MARKS = ("known", "look up", "skip")
PASS2_MODES = ("ask", "check")
WALK_STEPS = (
    "What is this paper?",
    "What is this paper about?",
    "What are the validations?",
    "What is theorized?",
    "What examples or code does the paper give, and how do they work?",
    "What are the real-world use cases?",
    "How can this paper be used?",
)
CHECK_LADDER = (
    "What is the problem?",
    "Why is it hard?",
    "What is the key idea?",
    "What is the evidence?",
    "What is assumed?",
)
FIVE_CS = ("category", "context", "correctness", "contributions", "clarity")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def empty_pass1_note() -> dict:
    return {
        "text": "",
        "background": [],
        "context": "",
        "five_cs": {name: "" for name in FIVE_CS},
        "decision": "",
        "reading_plan": [],
    }


def normalize_pass1_note(raw: object) -> dict:
    note = empty_pass1_note()
    if isinstance(raw, str):
        note["text"] = raw.strip()
        return note
    if not isinstance(raw, dict):
        return note
    note["text"] = str(raw.get("text", "")).strip()
    note["background"] = [item for item in raw.get("background", []) if isinstance(item, dict)]
    note["context"] = str(raw.get("context", "")).strip()
    five_cs = raw.get("five_cs", {})
    if isinstance(five_cs, dict):
        note["five_cs"] = {name: str(five_cs.get(name, "")).strip() for name in FIVE_CS}
    decision = str(raw.get("decision", "")).strip().lower()
    note["decision"] = decision if decision in {"stop", "continue"} else ""
    plan = raw.get("reading_plan", [])
    note["reading_plan"] = [str(item).strip() for item in plan if str(item).strip()] if isinstance(plan, list) else []
    return note


def normalize_nugget(raw: object) -> dict[str, str] | None:
    if not isinstance(raw, dict):
        return None
    claim = str(raw.get("claim", "")).strip()
    if not claim:
        return None
    return {
        "claim": claim,
        "source": str(raw.get("source", "")).strip(),
        "kept": "yes" if str(raw.get("kept", "")).strip().lower() in {"yes", "true", "1"} else "",
    }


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
    pass_name: str = "pass1"
    pass1_note: dict = None  # type: ignore[assignment]
    pass2_mode: str = "ask"
    current_section: str = ""
    check_question: str = ""
    check_index: int = 0
    walk_index: int = 0
    nuggets: list[dict[str, str]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.prerequisites is None:
            self.prerequisites = []
        if self.sidebar_thread is None:
            self.sidebar_thread = []
        if self.pass_name not in PASS_NAMES:
            self.pass_name = "pass1"
        self.pass1_note = normalize_pass1_note(self.pass1_note)
        if self.pass2_mode not in PASS2_MODES:
            self.pass2_mode = "ask"
        self.current_section = self.current_section or ""
        self.check_question = self.check_question or ""
        self.check_index = int(self.check_index or 0)
        self.walk_index = int(self.walk_index or 0)
        if self.walk_index < 0:
            self.walk_index = 0
        if self.walk_index > len(WALK_STEPS):
            self.walk_index = len(WALK_STEPS)
        cleaned = []
        for item in self.nuggets or []:
            nugget = normalize_nugget(item)
            if nugget:
                cleaned.append(nugget)
        self.nuggets = cleaned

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
                    "pass_name": self.pass_name,
                    "pass1_note": self.pass1_note,
                    "pass2_mode": self.pass2_mode,
                    "current_section": self.current_section,
                    "check_question": self.check_question,
                    "check_index": self.check_index,
                    "walk_index": self.walk_index,
                    "nuggets": self.nuggets,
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
        pass_name=str(payload.get("pass_name", "pass1") or "pass1"),
        pass1_note=payload.get("pass1_note", {}),
        pass2_mode=str(payload.get("pass2_mode", "ask") or "ask"),
        current_section=str(payload.get("current_section", "")),
        check_question=str(payload.get("check_question", "")),
        check_index=int(payload.get("check_index", 0) or 0),
        walk_index=int(payload.get("walk_index", 0) or 0),
        nuggets=list(payload.get("nuggets", [])),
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


def library_context(session: Session) -> str:
    papers = data_dir() / "papers"
    if not papers.is_dir():
        return "No other papers are in the local library yet."
    lines: list[str] = []
    for folder in sorted(papers.iterdir()):
        if not folder.is_dir() or folder.name == session.paper_id:
            continue
        paper_path = folder / "paper.md"
        if not paper_path.is_file():
            continue
        heading = ""
        for line in paper_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                heading = line.lstrip("#").strip()
                break
        lines.append(f"- {folder.name}: {heading or 'untitled paper'}")
    return "\n".join(lines) if lines else "No other papers are in the local library yet."


def save_pass1_note(session: Session, note: str | dict) -> Session:
    incoming = normalize_pass1_note(note)
    if isinstance(note, str):
        text = note.strip()
        if not text:
            raise ValueError("Pass 1 note is empty.")
        incoming["text"] = text
        incoming["background"] = session.pass1_note.get("background") or session.prerequisites
        incoming["five_cs"] = session.pass1_note.get("five_cs") or incoming["five_cs"]
        incoming["decision"] = session.pass1_note.get("decision", "")
        incoming["reading_plan"] = session.pass1_note.get("reading_plan") or []
        incoming["context"] = session.pass1_note.get("context", "")
    session.pass1_note = incoming
    background = incoming["background"] or session.prerequisites
    if background:
        session.prerequisites = [
            {
                "name": str(item.get("name", "")).strip(),
                "pointer": str(item.get("pointer", "")).strip(),
                "mark": str(item.get("mark", "")).strip(),
            }
            for item in background
            if isinstance(item, dict) and str(item.get("name", "")).strip()
        ]
        session.pass1_note["background"] = session.prerequisites
    session.pass_name = "pass1"
    session.save()
    return session


def mark_background(session: Session, name: str, mark: str, pointer: str = "") -> Session:
    cleaned_name = name.strip()
    cleaned_mark = mark.strip().lower()
    if cleaned_mark == "lookup":
        cleaned_mark = "look up"
    if not cleaned_name:
        raise ValueError("A background item name is required.")
    if cleaned_mark not in BACKGROUND_MARKS:
        raise ValueError("Mark must be known, look up, or skip.")
    updated = False
    items = []
    for item in session.prerequisites:
        current = dict(item)
        if str(current.get("name", "")).strip().lower() == cleaned_name.lower():
            current["name"] = cleaned_name
            current["mark"] = cleaned_mark
            if pointer.strip():
                current["pointer"] = pointer.strip()
            updated = True
        items.append(current)
    if not updated:
        items.append({"name": cleaned_name, "pointer": pointer.strip(), "mark": cleaned_mark})
    session.prerequisites = items
    session.pass1_note["background"] = items
    session.save()
    return session


def set_reading_pass(session: Session, pass_name: str) -> Session:
    cleaned = pass_name.strip().lower().replace(" ", "")
    aliases = {"1": "pass1", "2": "pass2", "3": "pass3", "pass1": "pass1", "pass2": "pass2", "pass3": "pass3"}
    resolved = aliases.get(cleaned)
    if resolved not in PASS_NAMES:
        raise ValueError("Pass must be pass1, pass2, or pass3.")
    session.pass_name = resolved
    if resolved != "pass2":
        session.pass2_mode = "ask"
        session.check_question = ""
    session.save()
    return session


def start_section_check(session: Session, section: str) -> Session:
    cleaned = section.strip()
    if not cleaned:
        raise ValueError("A section is required to start a guided check.")
    paper_excerpt(session, cleaned)
    session.pass_name = "pass2"
    session.pass2_mode = "check"
    session.current_section = cleaned
    session.check_index = 0
    session.check_question = CHECK_LADDER[0]
    session.save()
    return session


def advance_section_check(session: Session) -> Session:
    next_index = session.check_index + 1
    if next_index >= len(CHECK_LADDER):
        session.check_question = ""
        session.pass2_mode = "ask"
    else:
        session.check_index = next_index
        session.check_question = CHECK_LADDER[next_index]
    session.save()
    return session


def propose_nugget(session: Session, claim: str, source: str = "") -> Session:
    nugget = normalize_nugget({"claim": claim, "source": source})
    if nugget is None:
        raise ValueError("A nugget claim is required.")
    session.nuggets.append(nugget)
    session.pass_name = "pass3"
    session.save()
    return session


def keep_nugget(session: Session, index: int) -> Session:
    if index < 0 or index >= len(session.nuggets):
        raise ValueError("No nugget exists at that position.")
    nugget = session.nuggets[index]
    source = f" ({nugget['source']})" if nugget["source"] else ""
    update_understanding(session, nugget["claim"] + source)
    nugget["kept"] = "yes"
    session.save()
    return session


def current_walk_step(session: Session) -> str:
    if session.walk_index >= len(WALK_STEPS):
        return ""
    return WALK_STEPS[session.walk_index]


def advance_walk_step(session: Session) -> Session:
    if session.walk_index < len(WALK_STEPS):
        session.walk_index += 1
    session.save()
    return session


def format_pass_state(session: Session) -> str:
    note = session.pass1_note.get("text") or "No opening answer yet."
    step = current_walk_step(session) or "The step-by-step walk is complete."
    background = session.prerequisites or session.pass1_note.get("background") or []
    if background:
        background_text = "\n".join(
            f"- {item.get('name', '')}"
            + (f" ({item.get('pointer')})" if item.get("pointer") else "")
            for item in background
        )
    else:
        background_text = "No prerequisites listed yet."
    nugget_lines = []
    for index, item in enumerate(session.nuggets):
        kept = "kept" if item.get("kept") else "proposed"
        source = f" [{item['source']}]" if item.get("source") else ""
        nugget_lines.append(f"- {index}: {item['claim']}{source} ({kept})")
    nugget_text = "\n".join(nugget_lines) if nugget_lines else "No nuggets proposed yet."
    return "\n".join(
        [
            f"Active pass: {session.pass_name}",
            f"Current reading step: {step}",
            f"Pass 2 mode: {session.pass2_mode}",
            f"Current section: {session.current_section or 'none'}",
            f"Pending check question: {session.check_question or 'none'}",
            "<opening>\n" + note + "\n</opening>",
            "<prerequisites>\n" + background_text + "\n</prerequisites>",
            "<nuggets>\n" + nugget_text + "\n</nuggets>",
        ]
    )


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
