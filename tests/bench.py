"""NFR-01: guard latency on a 2,000-line file (in-process p95 and one cold subprocess run)."""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import guard  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    src = Path(d) / "big.py"
    src.write_text("".join(f"def f{i}(a):\n    return a + {i}\n\n" for i in range(700)))
    doc = "Texto normal con datos concretos.\n" * 2000
    cases = {
        "read": {"tool_input": {"file_path": str(src)}, "cwd": d},
        "write": {"tool_input": {"file_path": str(Path(d) / "n.md"), "content": doc}, "cwd": d},
    }
    for sub, payload in cases.items():
        times = []
        for _ in range(20):
            t = time.perf_counter()
            guard.main(["guard.py", sub], json.dumps(payload))
            times.append((time.perf_counter() - t) * 1000)
        times.sort()
        t = time.perf_counter()
        subprocess.run([sys.executable, "-I", str(ROOT / "scripts/guard.py"), sub], input=json.dumps(payload),
                       capture_output=True, text=True)
        cold = (time.perf_counter() - t) * 1000
        print(f"{sub}: p95 {times[18]:.1f} ms in-process, {cold:.0f} ms cold subprocess")
