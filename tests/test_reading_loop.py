import json
from pathlib import Path

import pytest

from nukta_cheen.mcp_server import (
    advance_reading_step,
    continue_section_check,
    keep_nugget,
    load_paper,
    mark_background,
    propose_nugget,
    record_summary_feedback,
    record_tutor_turn,
    save_pass1_note,
    save_reading_summary,
    set_reading_pass,
    show_understanding,
    start_section_check,
)
from nukta_cheen.patterns import load_patterns, summarize_patterns
from nukta_cheen.providers.registry import get_provider
from nukta_cheen.store import load_session, open_paper, update_understanding
from nukta_cheen.tutor import (
    answer_question,
    begin_section_check,
    generate_pass1,
    generate_summary,
    review_check_answer,
    review_rebuild,
    review_summary,
)


@pytest.fixture
def paper_env(tmp_path, monkeypatch):
    monkeypatch.setenv("NUKTA_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("NUKTA_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("NUKTA_PROVIDER", "fake")
    monkeypatch.setenv("NUKTA_MODEL", "fake")
    pdf = tmp_path / "tiny.pdf"
    pdf.write_bytes(_tiny_pdf("Tiny Paper. The score is the dot product of query and key."))
    return pdf


def _tiny_pdf(text: str) -> bytes:
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({safe}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n",
        b"4 0 obj<< /Length %d >>stream\n" % len(stream) + stream + b"\nendstream\nendobj\n",
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(pdf)


def test_open_paper_converts_and_summarizes(paper_env):
    session = open_paper(paper_env)
    assert "dot product" in session.paper_markdown
    understanding = session.understanding

    summary = generate_summary(session)
    saved = load_session(session.paper_id)

    assert summary.startswith("Reading summary")
    assert saved.summary == summary
    assert saved.understanding == understanding


def test_question_and_feedback_leave_understanding_unchanged(paper_env):
    session = open_paper(paper_env)
    update_understanding(session, "The paper scores query against key.")
    before = session.understanding

    answer = answer_question(session, "Show me this with a small Python code example.")
    generate_summary(session)
    review_summary("Make the next summary shorter and add a code example.")
    saved = load_session(session.paper_id)
    patterns = load_patterns()

    assert answer.startswith("Tutor answer for:")
    assert saved.understanding == before
    assert patterns["question_count"] == 1
    assert patterns["feedback_count"] == 1
    assert patterns["signals"]["wants_code"] >= 2
    assert patterns["signals"]["wants_short"] >= 1
    assert "wants code" in summarize_patterns()


def test_provider_selection(paper_env):
    provider = get_provider()
    ready, detail = provider.ready()
    assert provider.name == "fake"
    assert ready
    assert "ready" in detail.lower()

    settings_path = Path(paper_env).parent / "config" / "settings.json"
    assert not settings_path.exists() or json.loads(settings_path.read_text())


def test_plugin_tools_keep_understanding(paper_env):
    loaded = load_paper(str(paper_env))
    assert "What is this paper?" in loaded
    assert "Got it? Have questions? Or do we move ahead?" in loaded
    assert "Say go ahead" not in loaded
    save_pass1_note("This paper is the tiny paper.")
    mark_background("query and key", "known")
    advance_reading_step()
    set_reading_pass("pass2")
    start_section_check("dot product")
    continue_section_check()
    propose_nugget("The score is a dot product.", "tiny paper")
    save_reading_summary("A short summary of the tiny paper.")
    record_summary_feedback("Good, keep the summary short.")
    record_tutor_turn("What does the score mean?", "The score compares query and key.")
    assert show_understanding() == "No saved understanding yet."
    assert load_patterns()["feedback_count"] == 1


def test_open_paper_starts_pass1(paper_env):
    session = open_paper(paper_env)
    assert session.pass_name == "pass1"
    assert session.understanding == ""
    note = generate_pass1(session)
    saved = load_session(session.paper_id)
    assert note.startswith("This paper is the tiny paper.")
    assert "Prerequisites:" not in note
    assert saved.pass1_note["text"] == note
    assert saved.walk_index == 0
    assert saved.understanding == ""


def test_check_and_nugget_leave_understanding_until_kept(paper_env):
    session = open_paper(paper_env)
    generate_pass1(session)
    question = begin_section_check(session, "dot product")
    review = review_check_answer(session, "It compares query and key.")
    rebuild = review_rebuild(session, "The score is a product of query and key.")
    saved = load_session(session.paper_id)
    assert question.startswith("Check question")
    assert "dot product" in review
    assert "Nugget:" in rebuild
    assert saved.understanding == ""
    assert saved.nuggets[0]["kept"] == ""

    keep_nugget(0)
    kept = load_session(session.paper_id)
    assert "The score is a dot product" in kept.understanding
    assert kept.nuggets[0]["kept"] == "yes"


def test_old_session_files_load_with_pass1_defaults(paper_env):
    session = open_paper(paper_env)
    session_path = session.directory / "session.json"
    payload = json.loads(session_path.read_text(encoding="utf-8"))
    for key in ("pass_name", "pass1_note", "pass2_mode", "current_section", "check_question", "check_index", "walk_index", "nuggets"):
        payload.pop(key, None)
    session_path.write_text(json.dumps(payload), encoding="utf-8")
    loaded = load_session(session.paper_id)
    assert loaded.pass_name == "pass1"
    assert loaded.pass2_mode == "ask"
    assert loaded.walk_index == 0
    assert loaded.nuggets == []
    assert loaded.understanding == ""
