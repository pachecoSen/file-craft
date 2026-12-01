# Model routing for reading and writing work

Prices and limits verified on 2026-12-01 at https://platform.claude.com/docs/en/about-claude/pricing and
https://platform.claude.com/docs/en/models/overview. All four models: 1M-token context, 128K output.
Re-check before quoting prices to the user; they change.

| Model | Agent `model` value | $ per MTok in / out | Use it for |
|---|---|---|---|
| Haiku 5.5 | `haiku` | 0.10 / 0.50 up to 100K prompt tokens, then 0.50 / 2.50 | locating, filtering, inventories, log scans, many short files, checklists |
| Sonnet 5.5 | `sonnet` | 2 / 10 | everyday long-document work, interpreting and cross-checking |
| Opus 5.5 | `opus` | 4 / 20 | deep synthesis across many sources, prose editing |
| Fable 5.2 | `fable` | 8 / 40 | critical long-horizon analysis only |

Cache reads cost 0.1x input on most models, 0.05x on Opus 5.5 and Sonnet 5.5, 0.025x on Fable 5.2.
Batch API: 50% off. Neither applies to interactive subagent calls, so do not promise them to the user.

## Choosing the scout model

Pick by kind of work first, volume second.

1. Locate, extract or list → `haiku` (effort low).
2. Must interpret, relate or detect contradictions (PRD vs code, logic spread across sections, refactor
   impact) → `sonnet`.
3. Scout will accumulate more than ~70–80K tokens → `sonnet`, before Haiku's price step at 100K.
4. More than one document over ~1,500 lines to understand in depth, or 3–5 technical documents to cross
   → `sonnet`; `opus` if the synthesis is the deliverable.
5. Haiku returned something ambiguous or a spot-check failed → escalate to `sonnet`; do not retry Haiku.

## Not delegating

One file under ~1,000 lines or 60 KB, a known symbol, two ranged reads or fewer, or an immediate edit:
stay in the main thread. A subagent starts cold, pays its own prompt and tool definitions, and adds
latency.

## Scout prompt contract

Ask for: `path:Lstart-Lend`, one verbatim line copied from Read/Grep, and a short note per finding;
evidence and inference in separate lists; "not found" stated as "not found in <scope searched>".
