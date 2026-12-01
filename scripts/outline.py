"""Fast structural outline of a text file, returned to Claude when a full read is blocked."""
import ast
import re
from pathlib import Path

MAX_ITEMS = 60
SYMBOL_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:pub(?:\(\w+\))?\s+)?(?:async\s+)?(?:static\s+)?"
    r"(?:(?:public|private|protected|internal)\s+)*"
    r"(?:function\*?|func|fn|def|class|interface|struct|enum|trait|impl|type|module|"
    r"CREATE\s+(?:OR\s+REPLACE\s+)?(?:TABLE|VIEW|FUNCTION|PROCEDURE|INDEX))\s+[\w.$<>(), *]+",
    re.I,
)
SHELL_FN_RE = re.compile(r"^\s*(?:function\s+)?[A-Za-z_][\w-]*\s*\(\)\s*\{")
ARROW_RE = re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+\w+\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>")
MD_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+)")
YAML_KEY_RE = re.compile(r"^( {0,2})([A-Za-z0-9_.\"'-][^:#\n]{0,60}):(\s|$)")
JSON_KEY_RE = re.compile(r'^( {0,4}|\t{0,2})"([^"\n]{1,60})"\s*:')


def _python(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    items = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            items.append(f"L{node.lineno}-{node.end_lineno} {type(node).__name__.replace('Def', '').lower()} {node.name}")
            if isinstance(node, ast.ClassDef):
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        items.append(f"  L{sub.lineno}-{sub.end_lineno} def {sub.name}")
    return items


def _by_regex(lines, regexes, fmt=lambda m, ln: ln.strip()[:100]):
    items = []
    for n, ln in enumerate(lines, 1):
        for rx in regexes:
            m = rx.match(ln)
            if m:
                items.append(f"L{n} {fmt(m, ln)}")
                break
    return items


def build(path, text):
    """Return outline lines, or [] when the file has no usable structure (logs, csv, plain text)."""
    ext = Path(path).suffix.lower()
    lines = text.splitlines()
    if ext == ".py":
        items = _python(text)
        if items is None:
            items = _by_regex(lines, [SYMBOL_RE])
    elif ext in (".md", ".mdx", ".markdown", ".rst", ".adoc", ".txt"):
        items = _by_regex(lines, [MD_HEADING_RE])
    elif ext in (".yaml", ".yml"):
        items = _by_regex(lines, [YAML_KEY_RE], lambda m, ln: m.group(1) + m.group(2).strip())
    elif ext in (".json", ".jsonc"):
        items = _by_regex(lines, [JSON_KEY_RE], lambda m, ln: m.group(1) + m.group(2))
    elif ext in (".sh", ".bash", ".zsh"):
        items = _by_regex(lines, [SHELL_FN_RE])
    else:
        items = _by_regex(lines, [SYMBOL_RE, ARROW_RE])
    if len(items) > MAX_ITEMS:
        step = len(items) / MAX_ITEMS
        items = [items[int(i * step)] for i in range(MAX_ITEMS)] + [f"... {len(items)} entries total (sampled)"]
    return items
