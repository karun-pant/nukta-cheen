---
name: read-paper
description: Open a research paper PDF with the Nukta Cheen tutor and start Pass 1 of the three-pass reading process.
---

# Read a paper

The user wants to read a research paper.

1. Find the PDF path in the request. If it is missing, ask for it.
2. Call `load_paper` with that path.
3. Draft a Pass 1 note from the returned paper, saved understanding, library context, and patterns. Include background, the five Cs, a stop or continue decision for the reader, and a Pass 2 reading plan.
4. Call `save_pass1_note`.
5. Ask the reader to check each C and to mark each background item as known, look up, or skip.
6. When the reader marks an item, call `mark_background`.
7. When the reader chooses to continue, call `set_reading_pass` with `pass2`.

A question or a Pass 1 note does not change the saved understanding. Update understanding only when the user asks to save a note or keep a nugget.
