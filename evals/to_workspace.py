"""Convert a `claude plugin eval --json` result into the skill-creator workspace layout.

usage: python3 evals/to_workspace.py <run.json> <workspace/iteration-N> [--with-label with_skill]
"""
import argparse
import json
import os
from pathlib import Path

EVALS = Path(__file__).resolve().parent


def parse_trace(text):
    final, writes, edits, tools, blocks = None, {}, [], [], []
    for raw in text.splitlines():
        try:
            o = json.loads(raw)
        except ValueError:
            continue
        if o.get("type") == "result":
            final = o.get("result")
        for b in (o.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                inp = b.get("input", {})
                tools.append(f"{b['name']}: {json.dumps(inp, ensure_ascii=False)[:200]}")
                if b["name"] == "Write":
                    writes[os.path.basename(inp.get("file_path", "x"))] = inp.get("content", "")
                if b["name"] == "Edit":
                    edits.append(f"### {inp.get('file_path')}\n--- old\n{inp.get('old_string')}\n+++ new\n{inp.get('new_string')}\n")
            if b.get("type") == "tool_result":
                body = b.get("content")
                body = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
                if "file-craft" in body and ("blocked" in body or "guard" in body):
                    blocks.append(body[:600])
    return final, writes, edits, tools, blocks


def grader_text(case, name):
    return (EVALS / case / "graders" / f"{name}.md").read_text().split("---", 2)[2].strip()


def convert(run_json, ws, with_label):
    data = json.loads(Path(run_json).read_text())
    for case in data["cases"]:
        cdir = Path(ws) / case["name"]
        cdir.mkdir(parents=True, exist_ok=True)
        meta = {"eval_name": case["name"], "prompt": case["promptMarkdown"],
                "assertions": [grader_text(case["name"], g["name"]) for g in case["graders"]]}
        (cdir / "eval_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        for arm, label in (("with", with_label), ("without", "without_skill")):
            for run in case["arms"].get(arm) or []:
                rdir, out = cdir / label, cdir / label / "outputs"
                out.mkdir(parents=True, exist_ok=True)
                final, writes, edits, tools, blocks = parse_trace(run["graders"][0].get("evidence") or "")
                (out / "final_reply.md").write_text(final or "(no final reply captured)")
                for name, text in writes.items():
                    (out / f"written_{name}").write_text(text)
                if edits:
                    (out / "edits.md").write_text("\n".join(edits))
                (out / "tool_calls.txt").write_text("\n".join(tools))
                (out / "file_craft_blocks.txt").write_text("\n\n".join(blocks) or "(none)")
                exp = [{"text": grader_text(case["name"], g["name"]), "passed": g["passed"], "evidence": g["explanation"]}
                       for g in run["graders"]]
                passed = sum(e["passed"] for e in exp)
                (rdir / "grading.json").write_text(json.dumps({"expectations": exp, "summary": {
                    "passed": passed, "failed": len(exp) - passed, "total": len(exp), "pass_rate": run["score"]}},
                    ensure_ascii=False, indent=2))
                (rdir / "timing.json").write_text(json.dumps({
                    "total_tokens": 0, "duration_ms": run["durationSeconds"] * 1000,
                    "total_duration_seconds": run["durationSeconds"], "cost_usd": run["costUsd"],
                    "turns": run["turns"], "file_craft_blocks": len(blocks)}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_json")
    ap.add_argument("workspace")
    ap.add_argument("--with-label", default="with_skill")
    a = ap.parse_args()
    convert(a.run_json, a.workspace, a.with_label)
    print("converted", a.run_json, "->", a.workspace)
