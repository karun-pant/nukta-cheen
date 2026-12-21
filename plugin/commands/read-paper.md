---
name: read-paper
description: Open a research paper PDF with the Nukta Cheen tutor and summarize it using the current patterns.
---

# Read a paper

The user wants to read a research paper.

1. Find the PDF path in the request. If it is missing, ask for it.
2. Call `load_paper` with that path.
3. Write a reading summary from the returned paper, saved understanding, and patterns.
4. Call `save_reading_summary`.
5. Ask what should change in the next summary.
6. When the user answers, call `record_summary_feedback`.

Do not update the saved understanding unless the user asks to save a note.
