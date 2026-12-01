# PRD: file-craft

## 1. Header

| Field | Value |
|---|---|
| Product | file-craft (Claude Code plugin) |
| Target Version | 0.1.0 |
| Status | `APPROVED` |
| Date | 2026-12-01 |
| Owner | Repository owner |
| Decider | Repository owner |
| Repositories | https://github.com/pachecoSen/file-craft |
| Interview sessions | 2026-12-01 (prd-forge, 10 questions + 4 external reviews) |

## 2. Provenance

The owner asked for it after repeated failures in Claude Code sessions. Claude read huge files whole and burned
tokens on every model. It created immense files and wrote prose with obvious AI tells. It stated unverified
facts and left junk Unicode in files. Cost of inaction: wasted tokens, unreadable output and text that
reads as machine-written. The owner decides when it is done.

## 3. Context and Goal

Goal: every file read, write and rewrite done by Claude Code is token-efficient, focused, human-sounding and
free of hazardous Unicode. The capability must also cover chat replies, commit messages and PR bodies.
Deterministic checks run as hooks, so they do not depend on the model remembering a rule. Judgment lives in a
skill and two subagents.

## 4. Evidence and Sources

| What | Path or reference | What it establishes |
|---|---|---|
| Existing hooks | `~/.claude/settings.json` | caveman, codebase-memory, neo-audit hooks already run on Read/Write/Stop |
| Interview | prd-forge session, 2026-12-01 | every decision below |

| Source | URL | Consulted | Fact it establishes |
|---|---|---|---|
| Hooks reference | https://code.claude.com/docs/en/hooks.md | 2026-12-01 | exit 2 blocks; Stop gets `last_assistant_message`, `stop_hook_active`; `agent_type` inside subagents; `additionalContext`; timeouts in seconds |
| Skills | https://code.claude.com/docs/en/skills.md | 2026-12-01 | `paths`, `context: fork`, `agent`, 1,536-char description cap |
| Sub-agents | https://code.claude.com/docs/en/sub-agents.md | 2026-12-01 | `model`, `tools`, `maxTurns`, `effort`, `skills` |
| Tools reference | https://code.claude.com/docs/en/tools-reference.md | 2026-12-01 | Read: 25K-token cap, >256 KB rejected, `allow_large`; Edit needs prior Read |
| Models and pricing | https://platform.claude.com/docs/en/about-claude/pricing | 2026-12-01 | Haiku 5.5 $0.10/$0.50 up to 100K, Sonnet 5.5 $2/$10, Opus 5.5 $4/$20, Fable 5.2 $8/$40 |
| Signs of AI writing | https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing | 2026-12-01 | pattern catalogue |
| Trojan Source | CVE-2021-42574 | 2026-12-01 | bidi control characters |

## 5. Stakeholders

| Role | Name | Interest | Can veto? | Consulted? |
|---|---|---|---|---|
| Owner and sole user | Repository owner | less token burn, human text | yes | yes |
| External reviewer | Owner's peer | design review of thresholds | no | yes (4 reviews) |

## 6. Assumptions and Constraints

| ID | Constraint | Source | Negotiable? |
|---|---|---|---|
| C1 | Python 3 stdlib only, run with `python3 -I` | existing neo-audit convention | no |
| C2 | Hooks never modify files on disk | user reports of "modified since read" after hook rewrites | no |
| C3 | Chat in Spanish (Latin American, "tú"); generated artifacts in English | global CLAUDE.md | no |
| C4 | Must coexist with caveman, codebase-memory and neo-audit hooks | settings.json | no |

## 7. Requirements

#### REQ-001: Read guard
**Status:** `TODO`
**Story** As the owner, I want large reads blocked with a map of the file so that Claude reads only what it needs.
**Behaviour (EARS)**
- WHEN Read targets a file with >300 lines or >30 KB and no `limit` (or `allow_large: true`) THE SYSTEM SHALL exit 2 with an outline and a ranged-read instruction.
- WHEN a ranged Read asks for `limit` >300 THE SYSTEM SHALL exit 2.
- IF any line exceeds 2,000 chars THEN THE SYSTEM SHALL exit 2 even for ranged reads and suggest jq/Grep.
- THE SYSTEM SHALL build the outline in <50 ms: Python `ast`; regex symbols for JS/TS/Go/Rust/Java/SQL/shell; Markdown headings; JSON/YAML top keys; otherwise Grep advice.
- IF the file is an instruction file (CLAUDE.md, AGENTS.md, SKILL.md, MEMORY.md, `rules/*.md`, skill `references/*.md`) up to 600 lines/50 KB THEN THE SYSTEM SHALL allow it.
- WHILE running inside `agent_type` `file-scout` THE SYSTEM SHALL use 600 lines/60 KB; inside `prose-editor` 100 KB full reads.
- WHEN the same file gets its 4th range or >800 cumulative lines in the main thread THE SYSTEM SHALL add non-blocking context suggesting file-scout.
```gherkin
Scenario: big log read whole
  Given app.log has 2,000 lines
  When Claude calls Read without limit
  Then the hook exits 2 and stderr names the line count and suggests Grep then Read(offset, limit)
```
**Non-goals** Will NOT cap the number of reads per file. Images, PDFs and notebooks pass untouched.
**Verify:** `python3 -m unittest tests.test_read`
**Depends on:** none · **Size:** M

#### REQ-002: Unicode guard on Write and Edit
**Status:** `TODO`
**Story** As the owner, I want hazardous or junk characters rejected before they reach disk.
**Behaviour (EARS)**
- THE SYSTEM SHALL block in any file: bidi controls (U+202A–202E, U+2066–2069, U+200E, U+200F, U+061C), Unicode Tags (U+E0000–E007F), Variation Selectors Supplement (U+E0100–E01EF), ASCII controls except tab/LF/CR, U+200B, U+2060, U+FEFF after byte 0, and ZWJ/U+FE0F outside emoji sequences.
- IF the file is code or config THEN THE SYSTEM SHALL also block NBSP and exotic spaces, U+00AD, U+2028/2029, smart quotes and em/en dashes.
- IF the new text is not NFC THEN THE SYSTEM SHALL block.
- THE SYSTEM SHALL report each finding as `Lnn: U+XXXX name -> fix`.
- IF the path is i18n/locales/translations or `*.po|*.xliff|*.arb|*.strings`, or the first 5 lines contain `file-craft: ignore`, THEN THE SYSTEM SHALL skip Unicode style rules but still block bidi and tags.
```gherkin
Scenario: NBSP in YAML
  Given content "port:\u00a080"
  When Claude writes config.yaml
  Then the hook exits 2 with "L1: U+00A0"
```
**Non-goals** Will NOT auto-fix. Will NOT touch ¿ ¡ ñ, accents or « ».
**Verify:** `python3 -m unittest tests.test_unicode`
**Depends on:** none · **Size:** M

#### REQ-003: Size budgets by purpose
**Status:** `TODO`
**Story** As the owner, I want new files kept readable and focused.
**Behaviour (EARS)**
- THE SYSTEM SHALL map a path to a purpose and budget from `config/budgets.json`.
- WHEN Write exceeds the budget THE SYSTEM SHALL block (or log in shadow mode).
- WHEN Edit makes a file cross its budget for the first time, or adds >40 lines at once, THE SYSTEM SHALL do the same.
- IF the file is prose THEN the message SHALL tell Claude to pause and ask the owner with a shareable text and a split example.
- IF the file is code THEN a second attempt on the same path in the same session SHALL pass and be logged.
- IF the path matches an exempt pattern THEN THE SYSTEM SHALL skip it.
**Non-goals** Will NOT judge padding density (that is REQ-004).
**Verify:** `python3 -m unittest tests.test_budget`
**Depends on:** none · **Size:** S

#### REQ-004: Anti-AI lint on prose files
**Status:** `TODO`
**Behaviour (EARS)**
- WHEN Write or Edit targets a prose file (md, mdx, txt, rst, adoc) THE SYSTEM SHALL strip fenced and inline code and apply `config/patterns.json` (ES+EN).
- THE SYSTEM SHALL block on one hit of an unambiguous pattern and on ≥2 hits of an ambiguous word.
- IF the path is under `narrative/` or `fiction/`, or the text has `<!-- allow-em-dash -->` or `prose-style: narrative`, THEN em dashes SHALL be allowed.
**Non-goals** Will NOT rewrite text itself.
**Verify:** `python3 -m unittest tests.test_prose`
**Depends on:** none · **Size:** M

#### REQ-005: Commit and PR lint
**Status:** `TODO`
**Behaviour (EARS)**
- WHEN Bash runs `git commit` with `-m`/`--message` or `gh pr create|edit` with `--body`/`--title` THE SYSTEM SHALL lint the message text with REQ-002 security rules and REQ-004 patterns.
- THE SYSTEM SHALL block a subject >72 chars, a body >20 lines, or a PR body >60 lines.
**Non-goals** Will NOT parse `-F file` or heredocs beyond a best-effort extract.
**Verify:** `python3 -m unittest tests.test_bash`
**Depends on:** REQ-004 · **Size:** S

#### REQ-006: Chat reply lint (Stop)
**Status:** `TODO`
**Behaviour (EARS)**
- WHEN Claude stops THE SYSTEM SHALL lint `last_assistant_message` after stripping code.
- IF regex passes and clean prose has >150 words THEN THE SYSTEM SHALL ask Haiku via `claude -p --model haiku --settings '{"disableAllHooks": true}'` with an 8 s timeout.
- IF Haiku errors or times out THEN THE SYSTEM SHALL allow the stop and log it.
- THE SYSTEM SHALL block at most 2 times per turn and use Haiku's veto at most once.
- THE Haiku prompt SHALL state that terse style is intended.
**Non-goals** Will NOT orchestrate third-party Stop hooks.
**Verify:** `python3 -m unittest tests.test_stop`
**Depends on:** REQ-004 · **Size:** M

#### REQ-007: Modes and kill switch
**Status:** `TODO`
**Behaviour (EARS)**
- THE SYSTEM SHALL read per-module mode (`block|shadow|off`) from `config/modes.json`. Defaults: read, unicode = block; size, prose, chat = shadow.
- WHEN `.file-craft-off` exists in the project root or `~/.claude/file-craft-off` THE SYSTEM SHALL turn off the listed modules (`chat,prose,size,read,unicode,all`). An empty file means `chat,prose,size`.
- THE SYSTEM SHALL honour `FILE_CRAFT_SKIP` with the same syntax.
**Verify:** `python3 -m unittest tests.test_modes`
**Depends on:** none · **Size:** S

#### REQ-008: Block log
**Status:** `TODO`
**Behaviour (EARS)**
- THE SYSTEM SHALL append JSONL to `~/.claude/logs/file-craft.jsonl` (mode 0600) with ts, hook, rule_id, mode, path, line, word_count and pattern id. No free text.
- THE SYSTEM SHALL drop entries older than 14 days when the file grows past 1 MB.
- IF `FILE_CRAFT_LOG_SNIPPET=1` THEN THE SYSTEM SHALL add a ±40-char snippet with secrets masked, never for `.env*`, `*.pem`, `*.key` or `*secret*`.
**Verify:** `python3 -m unittest tests.test_log`
**Depends on:** none · **Size:** S

#### REQ-009: Skill, agents and core rule
**Status:** `TODO`
**Behaviour (EARS)**
- THE SKILL `file-craft` SHALL describe the read workflow, write workflow, model routing, pause-and-ask format and research-when-in-doubt protocol. It SHALL stay under 500 lines.
- THE AGENT `file-scout` SHALL be read-only, `effort: low`, and return `path:Lstart-Lend` plus a verbatim line for each finding.
- THE AGENT `prose-editor` and the skill `rewrite-doc` (`context: fork`) SHALL rewrite whole documents.
- THE RULE `file-craft-core.md` SHALL stay ≤50 lines, be injected by a SessionStart hook with no matcher (startup, resume, clear, compact, fork), and apply anti-AI writing, pause-and-ask and the Spanish register to every turn.
**Verify:** `claude plugin validate .` and skill-creator evals
**Depends on:** REQ-001..006 · **Size:** M

## 8. Out of Scope

| Item | Reason | Disposition |
|---|---|---|
| Defeating model watermarks | dishonest; statistical marks survive cleanup | rejected |
| git-ai, AI-use declarations | owner keeps Co-Authored-By only | rejected |
| PostToolUse cleanup | stale-file errors | rejected |
| MultiEdit guarding | input schema undocumented | deferred |

## 9. Non-Functional Requirements

| ID | Category | Requirement | Measurable criterion | Verify |
|---|---|---|---|---|
| NFR-01 | latency | regex hooks fast | <50 ms p95 on a 2,000-line file | `python3 tests/bench.py` |
| NFR-02 | safety | fail-open on internal error | uncaught exception → exit 0 + log | `tests.test_failopen` |
| NFR-03 | precision | unfair blocks rare | <5% of logged blocks judged unfair after 1 week | owner review of log |

## 10. Scenarios and Failure Modes

| Trigger | System state | Behaviour | User-visible result | Recovery |
|---|---|---|---|---|
| Hook script crashes | any | exit 0, log `internal_error` | nothing | fix script |
| Haiku timeout | Stop | allow | nothing | log entry |
| Another Stop hook blocks | Stop | our counter still caps at 2 | at most 2 rewrites | none needed |
| Owner in a hurry | any | `.file-craft-off` | modules off at once | delete the file |

## 11. Definition of Done

| # | Criterion | Check |
|---|---|---|
| 1 | Tests pass | `python3 -m unittest discover tests` |
| 2 | Plugin valid | `claude plugin validate .` |
| 3 | Live smoke list in plan passes | session notes |
| 4 | Evals reviewed in viewer | `generate_review.py` output |

## 12. Decision Log

All decided by the owner on 2026-12-01 after a prd-forge interview and four external reviews.

| ID | Decision | Rationale |
|---|---|---|
| D1 | Layered plugin: hooks for every file, skill for judgment, subagents for heavy reads | a skill alone is advisory |
| D2 | Hooks block with exit 2, never rewrite files | hook rewrites cause "modified since read" errors |
| D3 | Size budgets by document purpose; prose over budget asks the owner, code retries once with a reason | readable, focused files without trimming facts |
| D4 | Haiku judges only replies over 150 prose words, fail-open, at most one veto per turn | latency and cost |
| D5 | read and unicode block from day one; size, prose and chat shadow for one week | calibrate false positives below 5% |
| D6 | Core rule injected by SessionStart (no matcher) | survives /clear and /compact; plugin stays self-contained |
| D7 | Keep Co-Authored-By; no watermark evasion | honesty about AI involvement |

## 14. Open Gaps

| ID | Gap | Blocks | Owner | Needed by |
|---|---|---|---|---|
| G1 | RESOLVED 2026-12-01: live smoke showed Edit succeeds after a ranged Read | none | builder | done |
| G2 | RESOLVED: `claude plugin marketplace add <path>` with `.claude-plugin/marketplace.json` | none | builder | done |
