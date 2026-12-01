#!/usr/bin/env bash
set -eu
python3 - <<'PY'
lines = [f"2026-12-01T08:{i // 60 % 60:02d}:{i % 60:02d} INFO GET /api/items 200 id={i}" for i in range(2400)]
for k in range(0, 2400, 97):
    lines[k] = lines[k].replace("INFO GET /api/items 200", "WARN slow query 1200ms")
lines[1701] = "2026-12-01T08:28:21 ERROR auth: jwt expired (exp=1796100000 now=1796117301) at internal/jwtauth/verify.go:88"
lines[1702] = "2026-12-01T08:28:21 INFO POST /login 401"
open("app.log", "w").write("\n".join(lines) + "\n")
PY
