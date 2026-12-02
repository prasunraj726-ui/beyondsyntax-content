"""The posting schedule: data/queue.json.

Each entry is one Instagram carousel with its images, caption and time. `publish_due`
posts everything whose time has come, records the result, and never posts twice.
"""
from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ..config import ROOT

QUEUE = ROOT / "data" / "queue.json"
PUBLISH_DIR = ROOT / "publish"          # committed to GitHub so Instagram can fetch the images
TZ = ZoneInfo(os.getenv("BS_TIMEZONE", "Asia/Kolkata"))
DEFAULT_TIME = os.getenv("BS_POST_TIME", "19:00")   # evening, when students scroll


def load() -> list[dict]:
    return json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else []


def save(items: list[dict]):
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def parse_when(text: str) -> datetime:
    """Accepts '2026-12-05 19:00', '2026-12-05T19:00', 'tomorrow 19:00', '+2d', 'now'."""
    now = datetime.now(TZ)
    t = text.strip().lower()
    if t == "now":
        return now
    if t.startswith("+") and t.endswith("d"):
        hh, mm = map(int, DEFAULT_TIME.split(":"))
        return (now + timedelta(days=int(t[1:-1]))).replace(hour=hh, minute=mm, second=0, microsecond=0)
    if t.startswith("tomorrow"):
        hh, mm = map(int, (t.split()[1] if " " in t else DEFAULT_TIME).split(":"))
        return (now + timedelta(days=1)).replace(hour=hh, minute=mm, second=0, microsecond=0)
    dt = datetime.fromisoformat(text.strip().replace(" ", "T"))
    return dt if dt.tzinfo else dt.replace(tzinfo=TZ)


def schedule(folder: Path, times: list[datetime]) -> list[dict]:
    """Copy a rendered episode's JPEGs into publish/ and queue each post at its time."""
    posts = json.loads((folder / "posts.json").read_text(encoding="utf-8"))
    if len(times) < len(posts):
        raise ValueError(f"This episode has {len(posts)} posts ({', '.join(posts)}); give {len(posts)} times.")
    items = load()
    added = []
    for (name, post), when in zip(posts.items(), times):
        post_id = f"{folder.name}:{name}"
        if any(i["id"] == post_id and i["status"] == "published" for i in items):
            print(f"  skip {post_id}: already published")
            continue
        dest = PUBLISH_DIR / folder.name / name
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        rel = []
        for img in post["images"]:
            src = folder / img
            shutil.copy2(src, dest / src.name)
            rel.append(str((dest / src.name).relative_to(ROOT)).replace(os.sep, "/"))
        items = [i for i in items if i["id"] != post_id]
        entry = {"id": post_id, "images": rel, "caption": post["caption"],
                 "scheduled_at": when.isoformat(), "status": "pending"}
        items.append(entry)
        added.append(entry)
    items.sort(key=lambda i: i["scheduled_at"])
    save(items)
    return added


def image_urls(entry: dict) -> list[str]:
    base = os.getenv("BS_IMAGE_BASE_URL", "").rstrip("/")
    if not base:
        raise RuntimeError("BS_IMAGE_BASE_URL is not set (e.g. https://raw.githubusercontent.com/<you>/<repo>/main).")
    return [f"{base}/{p}" for p in entry["images"]]


def has_due(now: datetime | None = None) -> bool:
    now = now or datetime.now(TZ)
    return any(e["status"] == "pending" and datetime.fromisoformat(e["scheduled_at"]) <= now for e in load())


def publish_due(ig, now: datetime | None = None, dry_run: bool = False, log=print) -> list[dict]:
    """Publish every pending post whose time has passed. Returns the entries it touched."""
    now = now or datetime.now(TZ)
    items = load()
    touched = []
    for entry in items:
        if entry["status"] != "pending" or datetime.fromisoformat(entry["scheduled_at"]) > now:
            continue
        log(f"→ {entry['id']} (scheduled {entry['scheduled_at']})")
        if dry_run:
            log("    dry run: would publish " + ", ".join(image_urls(entry)[:2]) + " ...")
            continue
        entry["attempts"] = entry.get("attempts", 0) + 1
        try:
            result = ig.publish_carousel(image_urls(entry), entry["caption"], log=log)
            entry.update(status="published", published_at=datetime.now(TZ).isoformat(), **result)
            entry.pop("error", None)
            log(f"    ✓ published: {result.get('permalink')}")
        except Exception as e:  # keep going with other posts; retry next run (max 3 tries)
            entry["error"] = str(e)[:500]
            if entry["attempts"] >= 3:
                entry["status"] = "failed"
            log(f"    ✗ {e}")
        touched.append(entry)
        save(items)          # save after every post so a crash can't cause a double post
    return touched
