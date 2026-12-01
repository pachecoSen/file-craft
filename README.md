# file-craft

A Claude Code plugin that makes Claude read files in slices, keep the files it writes small and focused,
and write prose, commit messages, PR bodies and chat replies without the usual AI tells. Deterministic
checks run as hooks, so they do not depend on the model remembering a rule. Judgment lives in a skill and
two subagents.

## What it does

| Part | Event | Effect |
|---|---|---|
| Read guard | PreToolUse `Read` | blocks whole reads over 300 lines or 30 KB, ranges over 300 lines, and minified files; returns an outline |
| Write guard | PreToolUse `Write\|Edit` | blocks hazardous Unicode (bidi, tags, controls), NBSP and smart quotes in code, non-NFC text, AI-tell prose, and files over their purpose budget |
| Commit/PR guard | PreToolUse `Bash` | lints `git commit -m` and `gh pr create/edit` text and length |
| Chat guard | `Stop` | regex lint of each reply; Haiku style review for replies over 150 words of prose |
| `file-craft` skill | on demand | reading workflow, model routing, writing rules, research and pause-to-ask protocol |
| `file-scout` agent | on demand | read-only exploration of big files, returns ranges with verbatim evidence |
| `/rewrite-doc` | on demand | whole-document rewrite in an isolated `prose-editor` context |
| Core rule | `SessionStart` (all sources) | injects `rules/file-craft-core.md` (~1.6K chars) on startup, resume, clear, compact and fork |

Hooks never modify files. They exit 2 with a list of `line -> fix` items and Claude rewrites.

## Install

```bash
claude plugin marketplace add pachecoSen/file-craft
claude plugin install file-craft@file-craft
```

Requires `python3` on PATH. The chat guard calls `claude -p --model haiku` with hooks disabled.

## Modes and kill switch

`config/modes.json` sets each module (`read`, `unicode`, `size`, `prose`, `chat`) to `block`, `shadow`
(log only) or `off`. Defaults: `read` and `unicode` block; `size`, `prose` and `chat` start in shadow.

To switch modules off without restarting, create `.file-craft-off` in the project (or
`~/.claude/file-craft-off`) containing a comma list such as `chat,prose`. An empty file turns off
`chat,prose,size` and keeps the security checks. `all` turns everything off. `FILE_CRAFT_SKIP` works the
same way as an environment variable. Per-file opt-out: `file-craft: ignore` in the first 5 lines
(security checks still run).

## Configuration

- `config/budgets.json`: line budgets per purpose (README 200, PRD 400, code 300 non-blank, tests 600 ...)
  and exempt paths (lockfiles, generated, fixtures, migrations, schemas, IaC, translations).
- `config/patterns.json`: anti-AI regexes, Spanish and English.

## Log

`~/.claude/logs/file-craft.jsonl` (mode 0600, entries older than 14 days dropped past 1 MB): rule id,
mode, path, line and pattern id, never free text. `FILE_CRAFT_LOG_SNIPPET=1` adds a short masked snippet.
Count unfair blocks with `jq -r .rule_id ~/.claude/logs/file-craft.jsonl | sort | uniq -c`.

## Development

```bash
python3 -m unittest discover -s tests -t .
python3 tests/bench.py
claude plugin validate .
```

Requirements and decisions: `docs/PRD.md`.
