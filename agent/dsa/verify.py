"""Run the generated solution against its test cases in a separate Python process.

Nothing is rendered or approved until this passes. The code runs with a timeout
in a temporary folder, isolated mode (-I), and with no access to this project's modules.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .schemas import DSAProblem

RUNNER = r'''
import copy, json, sys
sys.setrecursionlimit(10000)
ns = {}
exec(open("solution.py", encoding="utf-8").read(), ns)
fn = ns[sys.argv[1]]
cases = json.load(open("cases.json", encoding="utf-8"))
results = []
for i, c in enumerate(cases):
    try:
        got = fn(*copy.deepcopy(c["args"]))
        ok = got == c["expected"] or (isinstance(got, tuple) and list(got) == c["expected"])
        results.append({"case": i, "ok": ok, "got": repr(got)[:200], "expected": repr(c["expected"])[:200]})
    except Exception as e:
        results.append({"case": i, "ok": False, "error": f"{type(e).__name__}: {e}"[:300]})
print(json.dumps(results))
'''


def verify(p: DSAProblem, timeout: int = 10) -> dict:
    cases = [p.example.model_dump()] + [t.model_dump() for t in p.tests]
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "solution.py").write_text(p.solution_code, encoding="utf-8")
        (d / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        (d / "runner.py").write_text(RUNNER, encoding="utf-8")
        try:
            proc = subprocess.run([sys.executable, "-I", "runner.py", p.function_name], cwd=d,
                                  capture_output=True, text=True, timeout=timeout,
                                  env={k:os.environ[k] for k in ("SYSTEMROOT","WINDIR","TEMP","TMP") if k in os.environ})
        except subprocess.TimeoutExpired:
            return {"passed": False, "summary": f"Timed out after {timeout}s (infinite loop?)", "results": []}
    if proc.returncode != 0:
        return {"passed": False, "summary": "Solution crashed: " + proc.stderr.strip()[-600:], "results": []}
    try:
        results = json.loads(proc.stdout)
        if not isinstance(results,list) or len(results)!=len(cases) or not all(
                isinstance(r,dict) and r.get("case")==i and type(r.get("ok")) is bool for i,r in enumerate(results)):
            raise ValueError
    except ValueError:
        return dict(passed=False, summary="Invalid test output", results=[])
    failed = [r for r in results if not r["ok"]]
    return {
        "passed": not failed,
        "summary": f"{len(results) - len(failed)}/{len(results)} cases passed (case 0 is the slide example)",
        "results": results,
    }


def failure_report(v: dict) -> str:
    lines = [v["summary"]]
    for r in v.get("results", []):
        if not r["ok"]:
            lines.append(json.dumps(r))
    return "\n".join(lines)
