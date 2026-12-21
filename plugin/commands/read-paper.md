---
name: read-paper
description: Open a research paper PDF with the Nukta Cheen tutor and start with what the paper is.
---

# Read a paper

The user wants to read a research paper.

1. Find the PDF path in the request. If it is missing, ask for it.
2. Call `load_paper` with that path.
3. Answer only the first question: what this paper is.
4. List prerequisites only if they are needed before reading, or if the paper explicitly says so. A prerequisite is not the paper's topic, and not a term the paper itself defines. If you list them, give each one a concise explainer and ask whether the reader knows them, or needs help with them first. If none are needed, do not invent a list.
5. Call `save_pass1_note` with that opening answer.
6. Call `record_tutor_turn` with the opening request and the answer.
7. End with: Got it? Have questions? Or do we move ahead? Leave the next step unnamed, and leave the reading process unexplained.
8. Wait. When the reader asks to move ahead, call `advance_reading_step` and answer only that next step. Treat "move ahead", "go", and "go ahead" as that request.

Give a summary only when the reader explicitly asks for one. A question or an opening answer does not change the saved understanding. Update understanding only when the user asks to save a note or keep a nugget.
