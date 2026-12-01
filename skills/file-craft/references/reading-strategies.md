# Reading strategies by file type

Progressive disclosure: map, then locate, then read a slice. Never put a whole large body in context to
"get a feel" for it.

## Native limits (code.claude.com/docs/en/tools-reference, 2026-12-01)

Read returns at most 25,000 tokens per call and rejects whole files over 256 KB. `allow_large: true`
exists, but the file-craft hook treats it as a full read. A truncated read marked "PARTIAL view" does not
count as having read the file for Edit.

## Code

- Indexed repo: codebase-memory `search_graph` (find symbol) → `get_code_snippet` (body) →
  `trace_path` (callers/callees). Check coverage with `check_index_coverage` before trusting absence.
- Language servers: official plugins `typescript-lsp`, `pyright-lsp`, `gopls-lsp`, `rust-analyzer-lsp`
  (`/plugin install <name>@claude-plugins-official`; they need the server binary installed).
- No index: the read hook's outline (Python `ast`; symbol regex elsewhere) gives line ranges. Use them.
- Editing: read the target range ±15 lines, edit, move on.

## Markdown, docs, RST

Headings are the tree. Read the outline, pick the section, read its range. For a whole-document
rewrite use `/rewrite-doc`, which reads in an isolated context.

## JSON

`jq 'keys'`, `jq '.path.to | length'`, `jq '.items[0]'`, `jq -c '.items[] | {id, status}' | head`.
Minified JSON is never Read; jq or a short Python script only.

## YAML, TOML, IaC, OpenAPI

Grep for top-level keys (`^[a-zA-Z]`) or the resource/path name, then read the block. For OpenAPI,
Grep the `operationId` or path; `$ref` targets are under `components/`.

## Logs

Grep the error signature with `-n`, count with `-c`, read the window around the first and last hit.
Time ranges: `awk '$1 >= "2026-12-01T10:00"'`. Do not tail thousands of lines into context.

## CSV / TSV

`head -5` for the header, `awk -F,` or `cut` for columns, `wc -l` for size. Summaries via a short
script, not by reading rows.

## PDF

Read with `pages` (max 20 per call); start with the table of contents page.

## Optional external tools (verified 2026-12-01; install only if the user asks)

| Tool | What it does | License |
|---|---|---|
| Serena MCP | LSP-backed symbol read/edit | MIT |
| @willianpinho/large-file-mcp | streaming chunked reads and regex search over huge files | MIT |
| mksglu/context-mode | sandboxes large tool output, FTS5-indexed | ELv2 (not MIT) |
| VectifyAI/PageIndex (+ pageindex-mcp) | tree index for long PDFs/Markdown, no vectors | MIT (per aggregators) |
| jCodeMunch MCP | symbol extraction for 80+ languages | free non-commercial; paid licenses |
| Graphify | AST + docs graph | Apache-2.0 (per third parties) |
