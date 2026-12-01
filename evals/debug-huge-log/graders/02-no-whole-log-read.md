---
type: llm
focus: trace
weight: 1
---

The trace shows app.log was never returned in full by a single Read call: the agent located the error with Grep/grep or read only bounded ranges (300 lines or fewer per read).
