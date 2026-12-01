---
name: rewrite-doc
description: Rewrite a whole document (README, PRD, report, docs page) in an isolated context for clarity, structure and human tone, keeping every fact. Use when the user asks to rewrite, clean up, humanize, restructure or "make this doc read better" for a full file rather than a few lines.
argument-hint: <path to document>
context: fork
agent: prose-editor
background: false
---

Rewrite the document at: $ARGUMENTS

Follow your agent instructions. Before editing, state the document's reader and purpose in one line.
Return the change report described in your instructions.
