import json
from pathlib import Path

import pytest

from nukta_cheen.mcp_server import (
    load_paper,
    record_summary_feedback,
    record_tutor_turn,
    save_reading_summary,
    show_understanding,
)
from nukta_cheen.patterns import load_patterns, summarize_patterns
from nukta_cheen.providers.registry import get_provider
from nukta_cheen.store import load_session, open_paper, update_understanding
from nukta_cheen.tutor import answer_question, generate_summary, review_summary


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
    assert "Generate a reading summary" in loaded
    save_reading_summary("A short summary of the tiny paper.")
    record_summary_feedback("Good, keep the summary short.")
    record_tutor_turn("What does the score mean?", "The score compares query and key.")
    assert show_understanding() == "No saved understanding yet."
    assert load_patterns()["feedback_count"] == 1
