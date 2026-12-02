"""No-API-key mode: generate content with the free Claude chat instead of the API.

1. `python run.py dsa prompt`  → writes prompts/next_prompt.md
2. Paste it into claude.ai, copy the JSON reply into a file (e.g. reply.json)
3. `python run.py dsa import reply.json` → validates, tests the code, renders slides
If tests fail, a ready-to-paste fix prompt is written to prompts/fix_prompt.md.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ..config import ROOT
from ..llm import _inline_refs
from . import prompts, roadmap
from .schemas import DSAProblem
from .verify import failure_report

PROMPT_DIR = ROOT / "prompts"

FORMAT_RULES = """
## How to reply
Reply with ONE JSON object and nothing else (no explanation before or after).
It must match this JSON Schema exactly. All fields are required unless marked optional.
Double-check every number in the traces against the example before replying.

```json
{schema}
```
"""


def _schema() -> str:
    return json.dumps(_inline_refs(DSAProblem.model_json_schema()), indent=1)


def write_prompt(pattern: str | None = None, difficulty: str | None = None, problem: str | None = None) -> Path:
    state = roadmap.load()
    slot_p, slot_d = roadmap.next_slot(state)
    body = prompts.CREATE.format(
        number=state["next_number"], pattern=pattern or slot_p, difficulty=difficulty or slot_d,
        problem_line=f"Problem to use: {problem}" if problem else "",
        previous=", ".join(roadmap.previous_titles(state)) or "none")
    text = f"{prompts.SYSTEM}\n---\n\n{body}\n{FORMAT_RULES.format(schema=_schema())}"
    PROMPT_DIR.mkdir(exist_ok=True)
    path = PROMPT_DIR / "next_prompt.md"
    path.write_text(text, encoding="utf-8")
    return path


def write_fix_prompt(problem_json: str, report: str) -> Path:
    text = (f"{prompts.SYSTEM}\n---\n\n"
            + prompts.FIX.format(report=report, problem_json=problem_json)
            + FORMAT_RULES.format(schema=_schema()))
    PROMPT_DIR.mkdir(exist_ok=True)
    path = PROMPT_DIR / "fix_prompt.md"
    path.write_text(text, encoding="utf-8")
    return path


def parse_reply(text: str) -> dict:
    """Pull the JSON object out of a chat reply, even if it's wrapped in ``` fences or prose."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    else:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("No JSON object found in the reply.")
        text = text[start:end + 1]
    return json.loads(text)


def load_problem(path: Path) -> DSAProblem:
    data = parse_reply(path.read_text(encoding="utf-8"))
    if "problem" in data and isinstance(data["problem"], dict):   # accept a package.json too
        data = data["problem"]
    return DSAProblem.model_validate(data)


def fix_hint(p: DSAProblem, v: dict) -> Path:
    return write_fix_prompt(json.dumps(p.model_dump(), indent=2, ensure_ascii=False), failure_report(v))
