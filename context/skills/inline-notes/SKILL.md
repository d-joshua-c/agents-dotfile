---
name: inline-notes
description: Answer a question written in a Markdown note when the user asks for an in-place answer.
---

Check that the user requested an edit and that the question is present in the target note.
If the user quotes a question in chat, reply in chat and leave the note untouched.
If several passages match, ask which passage to edit.

Keep the question intact. Insert a short answer directly below it, marked **Answer**.
Review the diff to ensure unrelated paragraphs did not change.
