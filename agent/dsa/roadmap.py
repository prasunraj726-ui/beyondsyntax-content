"""Pattern roadmap: what to post next, and what's already been posted.

State lives in data/dsa_roadmap.json so it survives between runs.
"""
from __future__ import annotations

import json
from datetime import date

from ..config import ROOT

STATE = ROOT / "data" / "dsa_roadmap.json"

# Ordered from first principles to advanced; ~3 problems per pattern.
PATTERNS = [
    ("Arrays & Hashing", ["Easy", "Medium", "Medium"]),
    ("Two Pointers", ["Easy", "Medium", "Medium"]),
    ("Sliding Window", ["Easy", "Medium", "Hard"]),
    ("Prefix Sums", ["Easy", "Medium", "Medium"]),
    ("Binary Search", ["Easy", "Medium", "Hard"]),
    ("Fast & Slow Pointers", ["Easy", "Medium", "Medium"]),
    ("Linked Lists", ["Easy", "Medium", "Medium"]),
    ("Stacks & Monotonic Stack", ["Easy", "Medium", "Hard"]),
    ("Trees: DFS & BFS", ["Easy", "Medium", "Medium"]),
    ("Heaps & Top-K", ["Medium", "Medium", "Hard"]),
    ("Graphs: BFS/DFS", ["Medium", "Medium", "Hard"]),
    ("Intervals & Greedy", ["Medium", "Medium", "Medium"]),
    ("Backtracking", ["Medium", "Medium", "Hard"]),
    ("Dynamic Programming 1D", ["Easy", "Medium", "Medium"]),
    ("Dynamic Programming 2D", ["Medium", "Medium", "Hard"]),
    ("Tries & Bit Manipulation", ["Medium", "Medium", "Medium"]),
]


def load() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"next_number": 1, "posted": []}


def save(state: dict):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def next_slot(state: dict) -> tuple[str, str]:
    """Return (pattern, difficulty) for the next challenge."""
    done = {}
    for e in state["posted"]:
        done[e["pattern"]] = done.get(e["pattern"], 0) + 1
    for pattern, diffs in PATTERNS:
        k = done.get(pattern, 0)
        if k < len(diffs):
            return pattern, diffs[k]
    return PATTERNS[-1][0], "Hard"


def previous_titles(state: dict) -> list[str]:
    return [e["title"] for e in state["posted"]]


def record(state: dict, number: int, pattern: str, title: str, slug: str):
    state["posted"].append({"number": number, "pattern": pattern, "title": title, "slug": slug,
                            "date": date.today().isoformat()})
    state["next_number"] = max(state["next_number"], number + 1)
    save(state)


def next_label(state: dict) -> str:
    pattern, diff = next_slot(state)
    return f"Challenge #{state['next_number']:03d} · {pattern} · {diff}"
