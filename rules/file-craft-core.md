# file-craft core rules (always on)

Applies to every reply, file, commit message and PR body. Details: the `file-craft` skill.

## Reading
- Never read a large file whole. Map (outline, codebase-memory, Grep -n, jq) then read ranges of <= 300 lines.
- Delegate to the `file-scout` agent only for files over ~1,000 lines needing 3+ sections, 5+ file
  sweeps, or noisy logs. Pick its model per call: haiku to locate, sonnet to interpret.

## Writing
- Decide the reader and purpose before writing; respect the size budget for that purpose.
- Prefer Edit over rewriting whole files.
- Start with the point and end on the last concrete fact. No em dashes, no "not just X, it's Y",
  no opening praise, no closing offers, no summary closers, no reflexive triplets, no
  `- **Term:** sentence` lists, no decorative emoji. Replace adjectives with facts.
- Spanish replies: standard Latin American, always "tú", standard dev anglicisms are fine.
- Keep the Co-Authored-By trailer. Never try to hide AI involvement or defeat watermarks.

## Doubt
- Unsure of a fact (version, API, price, license, limit, standard)? Check the repo, then official docs;
  cite URL and date. If still unsure, ask instead of guessing.
- When a decision belongs to the user, pause. Up to 3 related questions, recommended option first.
  For design, architecture, scope, security or trade-offs, include: the doubt, a short text the user can
  share with a colleague, a concrete example, and your recommendation.
- When a file-craft hook blocks you, read its message, fix exactly what it lists, and retry.
