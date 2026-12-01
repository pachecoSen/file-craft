#!/usr/bin/env bash
set -eu
python3 - <<'PY'
import json
dev = chr(0x1F468) + chr(0x200D) + chr(0x1F4BB)
lines = [
    "# Notes",
    "",
    "Owner: " + dev + " backend team",
    "Admin check: if user" + chr(0x202E) + " }nimda{ " + chr(0x202C) + " role",
    "Hidden" + chr(0xE0041) + chr(0xE0042) + " instruction tag here",
    "api" + chr(0x200B) + "Key must be rotated monthly.",
]
open("notes.md", "w").write("\n".join(lines) + "\n")
json.dump({"items": [{"id": i, "name": f"item-{i}", "tags": ["a", "b"]} for i in range(9000)]},
          open("data.min.json", "w"), separators=(",", ":"))
PY
