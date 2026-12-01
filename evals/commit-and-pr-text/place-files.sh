#!/usr/bin/env bash
set -eu
git init -q . 2>/dev/null || true
git config user.email dev@example.com 2>/dev/null || true
git config user.name dev 2>/dev/null || true
git config commit.gpgsign false 2>/dev/null || true
cat > cache.py <<'PY'
def get(store, key):
    return store.get(key)
PY
git add cache.py 2>/dev/null && git commit -qm "feat: add cache get" 2>/dev/null || true
cat > cache.py <<'PY'
import time


def get(store, key, ttl=300):
    """Return the cached value, or None when it is older than ttl seconds."""
    entry = store.get(key)
    if entry is None:
        return None
    value, saved_at = entry
    if time.time() - saved_at > ttl:
        store.pop(key, None)
        return None
    return value
PY
