"""Shared helpers: config, modes, kill switch, path classes, logging and per-session state."""
import fnmatch
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULES = ("read", "unicode", "size", "prose", "chat")
PROSE_EXT = {".md", ".mdx", ".txt", ".rst", ".adoc", ".markdown"}
CODE_EXT = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".cs", ".rb",
    ".php", ".swift", ".c", ".h", ".cpp", ".hpp", ".sql", ".sh", ".bash", ".zsh", ".ps1",
    ".json", ".jsonc", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".xml", ".html", ".css",
    ".scss", ".vue", ".svelte", ".tf", ".hcl", ".gradle", ".dockerfile", ".mk", ".lua",
}
I18N_RE = re.compile(r"(^|/)(i18n|locales?|translations)/|\.(po|pot|xliff|arb|strings)$")
SECRET_PATH_RE = re.compile(r"(^|/)\.env|\.pem$|\.key$|secret", re.I)


def load_json(name):
    with open(ROOT / "config" / name, encoding="utf-8") as fh:
        return json.load(fh)


def file_kind(path):
    """'prose', 'code' or 'other' (data, logs, unknown)."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in PROSE_EXT:
        return "prose"
    if ext in CODE_EXT or p.name in ("Dockerfile", "Makefile"):
        return "code"
    return "other"


def is_i18n(path):
    return bool(I18N_RE.search(str(path).replace(os.sep, "/")))


def glob_match(path, patterns):
    """Patterns without '/' match the basename; patterns with '/' match the whole path."""
    norm = "/" + str(path).replace(os.sep, "/").lstrip("/")
    name = os.path.basename(norm)
    for pat in patterns:
        if "/" in pat:
            if fnmatch.fnmatch(norm, pat) or fnmatch.fnmatch(norm, "*" + pat):
                return True
        elif fnmatch.fnmatch(name, pat):
            return True
    return False


def has_ignore_marker(text):
    head = "\n".join(text.splitlines()[:5])
    return "file-craft: ignore" in head


def _skip_set(raw):
    raw = raw.strip()
    if not raw:
        return {"chat", "prose", "size"}  # empty marker keeps security and read guard on
    mods = {m.strip() for m in raw.split(",") if m.strip()}
    return set(MODULES) if "all" in mods else mods


def skipped_modules(cwd):
    skip = set()
    env = os.environ.get("FILE_CRAFT_SKIP")
    if env is not None:
        skip |= _skip_set(env)
    candidates = [Path.home() / ".claude" / "file-craft-off"]
    here = Path(cwd or os.getcwd())
    for d in [here, *here.parents]:
        candidates.append(d / ".file-craft-off")
        if d == Path.home() or (d / ".git").exists():
            break
    for c in candidates:
        try:
            if c.is_file():
                skip |= _skip_set(c.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            pass
    return skip


def mode_for(module, cwd=None):
    if module in skipped_modules(cwd):
        return "off"
    return os.environ.get(f"FILE_CRAFT_MODE_{module.upper()}") or load_json("modes.json").get(module, "block")


def _log_path():
    return Path(os.environ.get("FILE_CRAFT_LOG", Path.home() / ".claude" / "logs" / "file-craft.jsonl"))


_SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|AKIA[0-9A-Z]{12,}|Bearer\s+\S+|[\w.+-]+@[\w-]+\.[\w.]+|\?\S*=\S*)")


def log_event(hook, rule_id, mode, path="", line=None, pattern="", word_count=None, snippet=None):
    entry = {"ts": int(time.time()), "hook": hook, "rule_id": rule_id, "mode": mode,
             "path": str(path), "line": line, "pattern": pattern, "word_count": word_count}
    if snippet and os.environ.get("FILE_CRAFT_LOG_SNIPPET") == "1" and not SECRET_PATH_RE.search(str(path)):
        entry["snippet"] = _SECRET_RE.sub("[masked]", snippet[:80])
    lp = _log_path()
    try:
        lp.parent.mkdir(parents=True, exist_ok=True)
        _rotate(lp)
        fd = os.open(lp, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _rotate(lp, max_bytes=1_000_000, keep_days=14):
    if not lp.exists() or lp.stat().st_size < max_bytes:
        return
    cutoff = time.time() - keep_days * 86400
    kept = []
    for raw in lp.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            if json.loads(raw).get("ts", 0) >= cutoff:
                kept.append(raw)
        except ValueError:
            continue
    lp.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")


def _state_path(session_id):
    base = Path(os.environ.get("FILE_CRAFT_STATE", Path.home() / ".claude" / "file-craft" / "state"))
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session_id or "nosession")
    return base / f"{safe}.json"


def load_state(session_id):
    try:
        return json.loads(_state_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(session_id, state):
    sp = _state_path(session_id)
    try:
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass
