#!/usr/bin/env bash
set -eu
python3 - <<'PY'
import json, os
os.makedirs("tests/fixtures", exist_ok=True)
json.dump({"cases": [{"in": i, "out": i + 1} for i in range(2000)]}, open("tests/fixtures/big.json", "w"), indent=2)
dev = chr(0x1F468) + chr(0x200D) + chr(0x1F4BB)
open("TEAM.md", "w").write("# Team\n\n- Luis " + dev + " backend\n")
PY
