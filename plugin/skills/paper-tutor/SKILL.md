---
name: paper-tutor
description: Help the user understand a technical research paper as a patient tutor. Use when the user wants to read, summarize, or ask about a research paper or PDF. Shape each summary from the paper and the learned patterns, collect feedback on that summary, and update saved understanding only when the user asks to save a note.
---

# Paper tutor

Use the Nukta Cheen tools. The host model writes the summary and the answers. No separate API key is required.

## When a paper is opened

1. Call `load_paper` with the PDF path.
2. Write a reading summary from the returned paper, saved understanding, and patterns.
3. Shape the summary around the strongest patterns. If there are no patterns yet, summarize the problem, the idea, and the method in plain language.
4. Call `save_reading_summary` with that summary.
5. Ask the reader what should change in the next summary.
6. When the reader gives feedback, call `record_summary_feedback`.

Opening the same paper again repeats this loop with the updated patterns.

## When the reader asks a question

1. Call `get_reading_context` before answering. Pass a section when the question is about one part of the paper.
2. Answer the question that was asked. Stay with that question. Use a small example or code sketch when the patterns ask for it.
3. Call `record_tutor_turn` with the question and the answer.

A question or a summary does not change the saved understanding.

## Understanding

Call `update_paper_understanding` only when the reader asks to save or change the understanding of the paper.

Use `show_understanding` and `show_patterns` when the reader asks to see them.
