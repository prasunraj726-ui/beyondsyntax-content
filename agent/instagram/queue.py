"""The posting schedule: data/queue.json.

Each entry is one Instagram carousel with its images, caption and time. `publish_due`
posts everything whose time has come, records the result, and never posts twice.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from .review import inspect_episode, fingerprint
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ..config import ROOT, configured_handle

QUEUE = ROOT / "data" / "queue.json"
PUBLISH_DIR = ROOT / "publish"          # committed to GitHub so Instagram can fetch the images
TZ = ZoneInfo(os.getenv("BS_TIMEZONE", "Asia/Kolkata"))
DEFAULT_TIME = os.getenv("BS_POST_TIME", "19:00")   # evening, when students scroll


def load() -> list[dict]:
    return json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else []


def save(items: list[dict]):
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    tmp = QUEUE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(QUEUE)
    if os.getenv("BS_CHECKPOINT") == "git":
        for args in (["add","data/queue.json"],["commit","-m","Checkpoint Instagram queue [skip ci]"],["push"]):
            subprocess.run(["git",*args], cwd=ROOT, check=True)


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
    pkg, posts, key, hashes = inspect_episode(folder, approved=True)
    if len(times)!=len(posts) or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError("Specify one increasing time per post")
    items = load()
    if any(e["id"].startswith(folder.name+":") and e["status"] in ("publishing","uncertain") for e in items):
        raise ValueError("Resolve uncertain posts first")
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
        entry = {"approved_by":pkg.approved_by,"digest":hashes[name],"order":list(posts).index(name),
                 "episode":folder.name,"id": post_id, "images": rel, "caption": post["caption"],
                 "scheduled_at": when.isoformat(), "status": "pending"}
        items.append(entry)
        added.append(entry)
    items.sort(key=lambda i: datetime.fromisoformat(i["scheduled_at"]))
    save(items)
    return added


def image_urls(entry: dict) -> list[str]:
    base = os.getenv("BS_IMAGE_BASE_URL", "").rstrip("/")
    if not base:
        raise RuntimeError("BS_IMAGE_BASE_URL is not set (e.g. https://raw.githubusercontent.com/<you>/<repo>/main).")
    return [f"{base}/{p}" for p in entry["images"]]


def eligible(entry, now, dry_run):
    if entry["status"]!="pending" or datetime.fromisoformat(entry["scheduled_at"])>now:
        return False
    if dry_run:
        return True
    from ..daily_review import may_publish
    return may_publish(entry,now)


def has_due(now: datetime | None = None, dry_run=False) -> bool:
    now = now or datetime.now(TZ)
    if any(e["status"] in ("publishing","uncertain") for e in load()):
        raise RuntimeError("Reconcile unresolved posts before continuing")
    return any(eligible(e,now,dry_run) for e in load())


def publish_due(ig, now: datetime | None = None, dry_run: bool = False, log=print) -> list[dict]:
    """Publish every pending post whose time has passed. Returns the entries it touched."""
    now = now or datetime.now(TZ)
    items = load()
    touched = []
    for entry in items:
        if not eligible(entry,now,dry_run):
            continue
        log(f"→ {entry['id']} (scheduled {entry['scheduled_at']})")
        if not entry.get("approved_by") or not entry.get("digest"):
            raise ValueError("Missing approval")
        paths = [ROOT / f for f in entry["images"]]
        if any(not p.resolve().is_relative_to(PUBLISH_DIR.resolve()) for p in paths):
            raise ValueError("Invalid image path")
        if entry["digest"] != fingerprint(paths,entry["caption"]):
            raise ValueError("Changed content requires fresh approval")
        urls = image_urls(entry)
        if dry_run:
            log(f"    verified {len(urls)} slides, no network calls")
            touched.append(entry)
            continue
        if any(e.get("episode")==entry["episode"] and e["order"]<entry["order"] and
               e["status"]!="published" for e in items):
            raise RuntimeError("Earlier post incomplete")
        if os.getenv("BS_LIVE") != "true":
            raise RuntimeError("Publishing disabled")
        expected = configured_handle().lstrip("@").lower()
        if not expected or ig.me()["username"].lower()!=expected:
            raise ValueError("Unexpected Instagram account")
        entry["status"]="publishing"
        save(items)  # push before sending anything to Instagram
        try:
            result=ig.publish_carousel(urls,entry["caption"],log=log)
        except Exception as exc:
            entry.update(status="uncertain",error=type(exc).__name__)
            save(items)
            raise RuntimeError("Check Instagram manually before retrying") from None
        entry.update(status="published",published_at=datetime.now(TZ).isoformat(),**result)
        save(items)
        touched.append(entry)
    return touched
