#!/usr/bin/env bash
set -eu
python3 - <<'PY'
import json, os
src = "".join(f"def handler_{i}(x):\n    return x + {i}\n\n" for i in range(300, 600))
open("legacy.py", "w").write('"""Legacy handlers."""\n\n' + src)
os.makedirs("tests/fixtures", exist_ok=True)
json.dump({"cases": [{"in": i, "out": i + 1} for i in range(50)]}, open("tests/fixtures/sample.json", "w"), indent=2)
PY
