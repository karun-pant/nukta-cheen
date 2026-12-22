"""Learn explanation preferences from questions and summary feedback."""

from __future__ import annotations

import json
from pathlib import Path

from nukta_cheen.paths import data_dir, write_private

SIGNALS = {
    "wants_code": ("code", "python", "numpy", "implement", "snippet", "runnable", "example"),
    "wants_intuition": ("intuition", "analogy", "intuitively", "plain language", "why", "simpler"),
    "wants_notation": ("notation", "symbol", "equation", "formula", "what does", "mean"),
    "wants_math": ("proof", "derive", "derivation", "theorem", "math"),
    "wants_short": ("short", "brief", "quickly", "in one sentence", "too long", "shorter"),
}

HISTORY_LIMIT = 50


def patterns_path() -> Path:
    return data_dir() / "patterns.json"


def _empty() -> dict:
    return {
        "question_count": 0,
        "feedback_count": 0,
        "signals": {name: 0 for name in SIGNALS},
        "questions": [],
        "feedback": [],
        "summary_style": [],
        "known_prerequisites": [],
        "ask_about_citations": True,
    }


def load_patterns() -> dict:
    path = patterns_path()
    patterns = _empty()
    if not path.exists():
        return patterns
    data = json.loads(path.read_text(encoding="utf-8"))
    patterns["question_count"] = int(data.get("question_count", 0))
    patterns["feedback_count"] = int(data.get("feedback_count", 0))
    patterns["signals"] = {name: int(data.get("signals", {}).get(name, 0)) for name in SIGNALS}
    patterns["questions"] = list(data.get("questions", []))[-HISTORY_LIMIT:]
    patterns["feedback"] = list(data.get("feedback", []))[-HISTORY_LIMIT:]
    patterns["summary_style"] = list(data.get("summary_style", []))
    patterns["known_prerequisites"] = [str(item) for item in data.get("known_prerequisites", [])]
    patterns["ask_about_citations"] = bool(data.get("ask_about_citations", True))
    return patterns


def save_patterns(patterns: dict) -> None:
    write_private(patterns_path(), json.dumps(patterns, indent=2) + "\n")


def classify(text: str) -> list[str]:
    lowered = text.lower()
    return [name for name, needles in SIGNALS.items() if any(needle in lowered for needle in needles)]


def _bump(patterns: dict, kinds: list[str]) -> None:
    for name in kinds:
        patterns["signals"][name] = patterns["signals"].get(name, 0) + 1


def observe_question(question: str) -> dict:
    patterns = load_patterns()
    kinds = classify(question)
    patterns["question_count"] += 1
    _bump(patterns, kinds)
    patterns["questions"].append({"text": question, "kinds": kinds})
    patterns["questions"] = patterns["questions"][-HISTORY_LIMIT:]
    save_patterns(patterns)
    return patterns


def preferred_style(patterns: dict | None = None) -> list[str]:
    patterns = patterns or load_patterns()
    ranked = sorted(patterns["signals"].items(), key=lambda item: item[1], reverse=True)
    return [name for name, score in ranked if score > 0][:3]


def remember_summary_style(style: list[str]) -> dict:
    patterns = load_patterns()
    patterns["summary_style"] = style
    save_patterns(patterns)
    return patterns


def apply_feedback(feedback: str) -> dict:
    text = feedback.strip()
    if not text:
        raise ValueError("Feedback is empty.")
    patterns = load_patterns()
    kinds = classify(text)
    lowered = text.lower()
    positive = any(word in lowered for word in ("good", "helpful", "clear", "useful", "works"))
    if positive and not kinds:
        kinds = list(patterns.get("summary_style") or preferred_style(patterns))
    patterns["feedback_count"] += 1
    _bump(patterns, kinds)
    patterns["feedback"].append({"text": text, "kinds": kinds, "positive": positive})
    patterns["feedback"] = patterns["feedback"][-HISTORY_LIMIT:]
    save_patterns(patterns)
    return patterns


def knows_prerequisite(name: str) -> bool:
    needle = name.strip().lower()
    return any(item.lower() == needle for item in load_patterns()["known_prerequisites"])


def remember_prerequisite(name: str, known: bool) -> dict:
    patterns = load_patterns()
    cleaned = name.strip()
    known_items = [item for item in patterns["known_prerequisites"] if item.lower() != cleaned.lower()]
    if known and cleaned:
        known_items.append(cleaned)
    patterns["known_prerequisites"] = known_items
    save_patterns(patterns)
    return patterns


def summarize_patterns(patterns: dict | None = None) -> str:
    patterns = patterns or load_patterns()
    known = ", ".join(patterns["known_prerequisites"]) or "none recorded yet"
    citation_rule = (
        "When a paper quotes another paper or concept, ask whether the reader knows it before the deep dive."
        if patterns["ask_about_citations"]
        else "Citation checks are off."
    )
    if patterns["question_count"] == 0 and patterns["feedback_count"] == 0:
        return (
            "No explanation patterns recorded yet. Start with a plain summary of the paper's problem, idea, and method. "
            + citation_rule
            + f" Known prerequisites: {known}."
        )

    style = preferred_style(patterns)
    style_text = ", ".join(name.replace("_", " ") for name in style) if style else "no strong preference yet"
    recent_feedback = patterns["feedback"][-3:]
    feedback_text = "; ".join(item["text"] for item in recent_feedback) if recent_feedback else "none yet"
    return (
        f"{patterns['question_count']} questions and {patterns['feedback_count']} summary reviews recorded. "
        f"Strongest preferences: {style_text}. Recent summary feedback: {feedback_text}. "
        f"{citation_rule} Known prerequisites: {known}."
    )
