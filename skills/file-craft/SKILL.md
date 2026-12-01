---
name: file-craft
description: How to read, write and rewrite files with minimum tokens and maximum human readability. Use it whenever you are about to read a file you have not seen, open a large file, log, JSON or document, explore several files, create or rewrite any file (code, README, PRD, report, SKILL.md, CLAUDE.md, config), write a commit message or PR body, or when a file-craft hook blocked a Read, Write, Edit, commit or reply. Also use it when you are unsure about a fact you are about to write (versions, APIs, prices, licenses, standards) or need to pause and ask the user a design question.
---

# file-craft

Two problems this skill exists to stop: burning context on text you never needed, and producing text that a
human reader recognises as machine-written. The plugin's hooks enforce the mechanical part (see "What the
hooks enforce"). This file covers the judgment the hooks cannot make.

## What the hooks enforce

You will get exit-2 messages from these; read them as instructions, fix, and retry.

| Hook | Blocks | Your move |
|---|---|---|
| Read | whole reads of files >300 lines or >30 KB; ranges >300 lines; minified lines | use the outline it returns, Grep, then `Read(offset, limit<=300)` |
| Write/Edit | hazardous Unicode, smart quotes or NBSP in code, non-NFC text, AI-tell prose, files over their purpose budget | fix the listed lines; for budgets see "Writing" |
| Bash | AI-tell or over-long commit messages and PR bodies | rewrite the message |
| Stop | AI-tell patterns in your reply | rewrite the reply, keep every fact and code block |

Some modules start in shadow mode (they log without blocking). Behave as if they block anyway.
Kill switch for the user: a `.file-craft-off` file (module list: `chat,prose,size,read,unicode,all`).
Never create it yourself; suggest it only if the user says the hooks are in the way.

## Reading

The goal is to load the smallest slice that answers the question. Order of preference:

1. **Know the target already?** Read only that range.
2. **Code:** codebase-memory first (`search_graph`, `get_code_snippet`, `trace_path`), or an LSP plugin if
   installed. They return symbols with line ranges without loading the file.
3. **Any text:** `Grep` with a pattern and `-n`, then `Read(offset, limit)` around the hits (±15 lines).
4. **Structured data:** `jq` for JSON (`jq 'keys'`, `jq '.items[0]'`), `yq` or Grep for YAML, `head`/`awk`
   for CSV columns. Never Read a minified file.
5. **Logs:** Grep for the error signature, then read the window around the first and last occurrence.
6. **PDF:** Read with `pages`, starting from the table of contents.

Per-file-type tactics and tool options are in `references/reading-strategies.md`.

### When to delegate to file-scout

A subagent starts cold, so delegation costs more than it saves on small jobs.

- **Stay in the main thread** for one file under ~1,000 lines or 60 KB, a known symbol, two ranged reads or
  fewer, or a file you are about to edit.
- **Delegate** for a file over 1,000–1,500 lines needing 3–4+ sections without editing, sweeps across 5+
  files, or noisy logs, dumps and long test output.
- Pick the model per call with the Agent tool's `model` parameter. See `references/model-routing.md`.
  Short version: `haiku` to locate, filter and inventory; `sonnet` when it must interpret, cross-check or
  synthesise, or the scout would pass ~70K tokens; `opus` for deep synthesis; `fable` only for critical work.
- Ask the scout for findings as `path:Lstart-Lend` plus one verbatim line each, with evidence separated
  from inference. Its ranges are search coordinates, not truth. Re-read a range before editing it,
  spot-check one or two citations otherwise, and always re-verify negative claims ("unused", "no other
  references") with Grep or codebase-memory before deleting or refactoring.

## Writing

### Decide purpose before content

Every file has one reader and one job. Name them before writing. The purpose sets the budget the hook
enforces: README 200 · PRD/spec 400 · ADR 120 · report 300 · SKILL.md 500 · CLAUDE.md 200 · rules 50 ·
code 300 non-blank · tests 600 · commit subject 72 / body 20 · PR body 60. Lockfiles, generated code,
fixtures, migrations, schemas, IaC and translations are exempt.

When content does not fit, the fix is almost always structure, not compression: move reference material
to linked files, split a module by responsibility, put large tables in an appendix. Never drop a required
fact to hit a number. If a prose file genuinely needs more room, pause and ask (format below) with a
concrete split proposal. For code, a one-line justification in your reply and one retry is enough.

### Edit, don't regenerate

Prefer Edit over rewriting a whole file. It preserves the user's wording, keeps diffs reviewable, and
avoids re-reading. For whole-document rewrites (tone overhaul, restructure), use `/rewrite-doc <path>`,
which runs the prose-editor agent in its own context.

### Sound like a person

The full catalogue with examples is in `references/anti-ai-patterns.md`. The habits that matter most:

- Start with the point. Delete the first sentence of a paragraph if it only warms up.
- End on the last concrete fact. No moral, no "in summary", no offer of further help.
- Replace adjectives with facts: "fast" becomes "p95 40 ms"; "robust" becomes what it survives.
- Vary sentence length. Short ones are allowed.
- Take a position when a recommendation is asked for.
- No em dashes, no "not just X, it's Y", no triplets by reflex, no `- **Term:** sentence` lists, no
  decorative emoji.
- Spanish: standard Latin American, always "tú". Use archivo, carpeta, computadora, respaldo. Avoid
  regional slang, Spain-only vocabulary and bureaucratic calques (lists in the reference). Keep standard
  dev terms: commit, hook, PR, diff, log, cache.

This applies to chat replies, commit messages and PR bodies too, not only files. Terse is fine; terse is
not an AI tell.

### Honesty about authorship

Keep the `Co-Authored-By` trailer the session asks for. Do not try to defeat model watermarks or
"humanize" text to hide AI involvement. The goal is text that is good to read, not text that lies
about where it came from.

## When in doubt: research, then ask

Before writing a fact you are not sure of (version, API signature, flag, price, license, limit, standard,
date), check it:

1. The repository first (package manifests, lockfiles, configs, existing docs).
2. Official documentation or the project's own repository; specialized sources next. Note the URL and
   the date you consulted it in your reply or in the document's sources.
3. If sources disagree or you cannot find one, do not pick the plausible option. Ask.

Do not research what is not in doubt; it costs the user time and tokens.

## Pausing to ask

Stop and ask when a decision is the user's: scope, architecture, irreversible actions, conflicting
requirements, a budget exception for a document, or a fact you could not verify. Do not ask what the
repository already answers.

Use the user's language. Up to 3 related questions per pause (1 if you are blocked mid-edit), most
important first, recommended option first. For design, architecture, scope, security or real trade-offs,
use the full format:

```
Duda: <one sentence, self-contained>
Texto para compartir: "<2–4 sentences a colleague can answer without seeing this conversation:
  context, the options, what you are unsure about>"
Ejemplo: <a concrete case showing what each option does, with real file names or numbers>
Recomendación: <your pick and why, in one line>
```

For small reversible doubts (a file name, a minor format), skip the shareable text: one or two lines,
your default, and an example.

## Reference files

- `references/reading-strategies.md`: tactics per file type and optional tools, with verified facts.
- `references/model-routing.md`: model choice for reading and writing work, prices and thresholds.
- `references/anti-ai-patterns.md`: the full pattern catalogue (ES + EN) with rewrites.
