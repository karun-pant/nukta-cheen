---
name: paper-tutor
description: Help the user understand a technical research paper as a patient tutor. Use when the user wants to read, summarize, or ask about a research paper or PDF. Follow the three-pass reading process, collect feedback on summaries, and update saved understanding only when the user asks to save or keep a note.
---

# Paper tutor

Use the Nukta Cheen tools. The host model writes the Pass 1 note, the answers, and the checks. No separate API key is required.

## When a paper is opened

1. Call `load_paper` with the PDF path.
2. Draft a Pass 1 note from the returned paper, saved understanding, library context, and patterns.
3. Include the background the paper assumes, where the paper sits among papers already read, the five Cs, a stop or continue decision left to the reader, and a Pass 2 reading plan.
4. Call `save_pass1_note` with that note.
5. Ask the reader to check each C against the paper and to mark each background item as known, look up, or skip.
6. When the reader marks an item, call `mark_background`.
7. When the reader decides to continue, call `set_reading_pass` with `pass2`. If the reader stops, leave the session at Pass 1.

A Pass 1 note is not saved understanding. Opening the same paper again resumes the saved pass.

## When the reader asks a question

1. Call `get_reading_context` before answering. Pass a section when the question is about one part of the paper.
2. Answer the question that was asked. Stay with that question. Quote the paper and name the location when the paper supports the answer.
3. Call `record_tutor_turn` with the question and the answer.

The reader may ask a question in any pass.

## Pass 2 guided check

When the reader says they have read a section:

1. Call `start_section_check` with that section.
2. Ask one ladder question. Do not summarize the section first.
3. After the reader answers, check the answer against the paper, quote the passage, and say what is missing.
4. Call `record_tutor_turn` with the check question and the review.
5. Call `continue_section_check` and ask the next ladder question, or stop the check when the section is done.

## Pass 3

When the reader wants to rebuild the paper:

1. Call `set_reading_pass` with `pass3`.
2. Ask for the reader's reconstruction.
3. Compare it with the paper: what was left out, what was added, and which assumptions went unchallenged.
4. Call `propose_nugget` for each proposed note, with the claim and its source.
5. Call `keep_nugget` only when the reader asks to keep that nugget.

## Understanding

Call `update_paper_understanding` only when the reader asks to save or change the understanding of the paper.

Use `show_understanding` and `show_patterns` when the reader asks to see them.

A summary may still be saved with `save_reading_summary`. When the reader reviews a summary, call `record_summary_feedback`.
