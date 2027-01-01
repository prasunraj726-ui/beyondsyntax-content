#!/usr/bin/env python3
"""Cognisyntax content agent.

Examples
  python run.py create "Why your RAG chatbot answers with outdated policies" --track ai_engineering
  python run.py create "Two-pointer technique" --track dsa --source notes.md
  python run.py render examples/rag_stale_policy.json        # re-render, no API calls
  python run.py approve output/<slug> --by "Rini"

DSA mode (challenge post + walkthrough post, with Bit the mascot)
  python run.py dsa next                                  # what's next on the roadmap
  python run.py dsa create                                # next pattern on the roadmap
  python run.py dsa create --pattern "Sliding Window" --difficulty Medium
  python run.py dsa create --problem "longest substring without repeating characters"
  python run.py dsa render examples/dsa_002_find_duplicate.json
  python run.py dsa winners output/dsa/002-find-the-duplicate --first @asha --clearest @dev
  python run.py dsa approve output/dsa/002-find-the-duplicate --by "Rini"
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):   # Windows consoles: never crash on → ✓ etc.
    try:
        _stream.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

from agent.config import ROOT
from agent.pipeline import ContentPackage
def render_all(pkg, out):
    from agent.render_outputs import render_all as render
    return render(pkg, out)


def _print_result(out: Path, pkg: ContentPackage, files: dict):
    r = pkg.latest_review
    print(f"\nStatus: {pkg.status}" + (f" | review {r.total}/100" if r else ""))
    for group, paths in files.items():
        print(f"  {group}: {len(paths)} file(s)")
    print(f"Output: {out}\nNext: read {out / 'REVIEW.md'}, then approve.")


def cmd_create(a):
    from agent import pipeline
    source = Path(a.source).read_text(encoding="utf-8") if a.source else None
    pkg = pipeline.run(a.topic, a.track, source)
    out = Path(a.out) / pkg.canonical.slug
    files = render_all(pkg, out)
    _print_result(out, pkg, files)


def cmd_render(a):
    src = Path(a.package)
    if src.is_dir():
        src = src / "package.json"
    pkg = ContentPackage.model_validate_json(src.read_text(encoding="utf-8"))
    out = Path(a.out) / pkg.canonical.slug
    files = render_all(pkg, out)
    _print_result(out, pkg, files)


def cmd_approve(a):
    path = Path(a.folder) / "package.json"
    pkg = ContentPackage.model_validate_json(path.read_text(encoding="utf-8"))
    if pkg.status == "needs_human_fix" and not a.force:
        sys.exit("This package did not pass review. Fix it, then approve with --force.")
    pkg.status, pkg.approved_by = "approved", f"{a.by} @ {datetime.now(timezone.utc).isoformat()}"
    path.write_text(pkg.model_dump_json(indent=2), encoding="utf-8")
    print(f"Approved by {a.by}. Ready to publish.")


# ------------------------------------------------------------------ DSA mode
def _dsa_out(a, pkg):
    return Path(a.out) / "dsa" / f"{pkg.problem.number:03d}-{pkg.problem.slug}"


def _dsa_load(path):
    from agent.dsa.schemas import DSAPackage
    path = Path(path)
    if path.is_dir():
        path = path / "package.json"
    return path, DSAPackage.model_validate_json(path.read_text(encoding="utf-8"))


def _dsa_done(out, pkg, files):
    print(f"\nStatus: {pkg.status} | {pkg.verification.get('summary', '')}")
    for name, imgs in files.items():
        print(f"  {name}: {len(imgs)} slides")
    print(f"Output: {out}\nNext: read {out / 'CAPTIONS.md'}, then approve and schedule it:\n"
          f"  python run.py dsa approve {out} --by REVIEWER\n  python run.py ig schedule {out}")


def cmd_series(a):
    from agent.dsa import season
    if a.day is None:
        row=season.upcoming()
        if not row:
            print("All 150 days are reserved. See ig queue for delivery status.")
            return
        a.day=row["day"]
    if a.render:
        print(season.build(a.day, a.through or a.day, a.out))
    else:
        print(json.dumps(season.lesson(a.day), ensure_ascii=False, indent=2))


def cmd_dsa_next(a):
    if not a.classic:
        from agent.dsa.season import upcoming
        row=upcoming()
        print(f"Day {row['day']} of 150 · {row['date']} · {row['title']}" if row else "All days reserved")
        return
    from agent.dsa import roadmap
    st = roadmap.load()
    print(roadmap.next_label(st))
    for e in st["posted"][-5:]:
        print(f"  scheduled #{e['number']:03d} {e['pattern']}: {e['title']}")


def cmd_dsa_create(a):
    from agent.dsa import pipeline, roadmap
    pkg = pipeline.create(a.pattern, a.difficulty, a.problem)
    out = _dsa_out(a, pkg)
    _dsa_done(out, pkg, pipeline.render_all(pkg, out))


def cmd_dsa_render(a):
    from agent.dsa import pipeline
    from agent.dsa.verify import verify
    _, pkg = _dsa_load(a.package)
    pkg.verification = verify(pkg.problem)
    if not pkg.verification["passed"]:
        sys.exit(pkg.verification["summary"])
    if pkg.status=="draft": pkg.status="awaiting_approval"
    out = _dsa_out(a, pkg)
    _dsa_done(out, pkg, pipeline.render_all(pkg, out))


def cmd_dsa_prompt(a):
    from agent.dsa import chatmode
    path = chatmode.write_prompt(a.pattern, a.difficulty, a.problem)
    print(f"Prompt written to {path}\n\n1. Open claude.ai, paste the whole file as your message."
          f"\n2. Save Claude's JSON reply as a file, e.g. reply.json"
          f"\n3. python run.py dsa import reply.json")


def cmd_dsa_import(a):
    from agent.dsa import chatmode, pipeline, roadmap
    from agent.dsa.schemas import DSAPackage
    from agent.dsa.verify import verify
    from pydantic import ValidationError
    try:
        prob = chatmode.load_problem(Path(a.reply))
    except (ValueError, ValidationError) as e:
        sys.exit(f"Couldn't read the reply: {str(e)[:1500]}\nAsk Claude to reply with only the JSON object.")
    st = roadmap.load()
    prob.number = a.number or st["next_number"]
    v = verify(prob)
    print(f"Tests: {v['summary']}")
    if not v["passed"]:
        fix = chatmode.fix_hint(prob, v)
        sys.exit(f"The solution failed its tests. Paste {fix} into the same Claude chat, "
                 f"save the new reply and import it again.")
    pkg = DSAPackage(problem=prob, verification=v, status="awaiting_approval")
    out = _dsa_out(a, pkg)
    _dsa_done(out, pkg, pipeline.render_all(pkg, out))


def cmd_dsa_winners(a):
    from agent.dsa import pipeline
    path, pkg = _dsa_load(a.folder)
    w = pkg.winners
    w.first_solve, w.clearest, w.boss = a.first or w.first_solve, a.clearest or w.clearest, a.boss or w.boss
    out = path.parent
    pipeline.render_all(pkg, out)
    print(f"Winners updated; slides re-rendered in {out}.\nIf it's already scheduled, re-run "
          f"`python run.py ig schedule {out} --at ...` with the same times, then push.")


def cmd_dsa_approve(a):
    from datetime import datetime, timedelta, timezone
    from agent.instagram.review import inspect_episode
    path = Path(a.folder)/"package.json"
    pkg, _, pkg_key, _ = inspect_episode(path.parent)
    if not a.by.strip(): sys.exit("Reviewer required")
    pkg.approval_digest = pkg_key
    pkg.status, pkg.approved_by = "approved", f"{a.by} @ {datetime.now(timezone.utc).isoformat()}"
    path.write_text(pkg.model_dump_json(indent=2), encoding="utf-8")
    if getattr(pkg,"series",None) == "DSA150":
        print(f"Approved day {pkg.day} by {a.by}.")
        return
    from agent.dsa.pipeline import captions
    (path.parent/"CAPTIONS.md").write_text(captions(pkg), encoding="utf8")
    print(f"Approved by {a.by}.")


# ------------------------------------------------------------- Instagram
def _ig():
    from agent.instagram.publisher import Instagram, InstagramError
    try:
        return Instagram()
    except InstagramError as e:
        sys.exit(str(e))


def cmd_ig_check(a):
    ig = _ig()
    me = ig.me()
    from agent.config import configured_handle
    handle=configured_handle().lstrip("@")
    if not handle or handle.lower()!=me["username"].lower():
        sys.exit("Set BS_INSTAGRAM_HANDLE to the expected account")
    print(f"Connected: @{handle} ({ig.login} login)")
    if ig.login == "unified" and not ig.can_publish():
        sys.exit("Publishing permission missing")
    lim = ig.publishing_limit()
    print(f"Posts published via API in the last 24h: {lim.get('quota_usage', '?')} "
          f"of {lim.get('config', {}).get('quota_total', '?')}")


def cmd_ig_schedule(a):
    from agent.instagram import queue
    posts = json.loads((Path(a.folder) / "posts.json").read_text(encoding="utf-8"))
    if list(posts)==["daily"] and not a.at:
        from agent.dsa.season import lesson
        day = int(Path(a.folder).name.split("-")[0])
        a.at=[lesson(day)["date"]+" 19:00"]
    if a.at:
        times = [queue.parse_when(t) for t in a.at]
    else:  # default: challenge tomorrow, walkthrough part(s) two days later, an hour apart
        first = queue.parse_when("tomorrow")
        times = [first] + [queue.parse_when("+3d") + timedelta(hours=i) for i in range(len(posts) - 1)]
    if any(t <= datetime.now(queue.TZ) for t in times):
        sys.exit("Choose future times for scheduling")
    for e in queue.schedule(Path(a.folder), times):
        print(f"  queued {e['id']} for {e['scheduled_at']} ({len(e['images'])} slides)")
    if list(posts)==["daily"]: return
    from agent.dsa import roadmap
    _, pkg = _dsa_load(a.folder)
    st = roadmap.load()
    prob = pkg.problem
    if not any(e["number"] == prob.number for e in st["posted"]):
        roadmap.record(st, prob.number, prob.pattern, prob.title, prob.slug)
    print("Commit and push (git add publish data && git commit -m 'schedule' && git push) "
          "so GitHub can post it.")


def cmd_ig_queue(a):
    from agent.instagram import queue
    items = queue.load()
    if not items:
        print("Queue is empty.")
    for e in items:
        extra = e.get("permalink") or e.get("error", "")
        print(f"  [{e['status']:9}] {e['scheduled_at'][:16]}  {e['id']}  {extra}")


def cmd_ig_publish_due(a):
    from agent.instagram import queue
    if a.all and not a.dry_run: sys.exit("--all requires --dry-run")
    now = datetime.max.replace(tzinfo=timezone.utc) if a.all else datetime.now(queue.TZ)
    if not queue.has_due(now, dry_run=a.dry_run):  # don't touch Instagram (or need a token) when nothing is due
        print("Nothing due.")
        return
    if not a.dry_run and __import__("os").getenv("BS_LIVE") != "true":
        sys.exit("Publishing disabled")
    touched = queue.publish_due(None if a.dry_run else _ig(), now=now, dry_run=a.dry_run)
    if not touched and not a.dry_run:
        print("Nothing due.")
    if any(e["status"] == "failed" for e in touched):
        sys.exit(1)


def cmd_ig_refresh(a):
    r = _ig().refresh_token()
    if a.raw:  # used by the GitHub workflow; prints only the token
        print(r["access_token"])
        return
    days = int(r.get("expires_in", 0)) // 86400
    print(f"Token refreshed for ~{days} days. Use the refresh workflow to store it.")


def main():
    p = argparse.ArgumentParser(description="Cognisyntax content agent")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create", help="Generate a full content package from a topic")
    c.add_argument("topic")
    c.add_argument("--track", choices=["ai_engineering", "dsa", "system_design"], default="ai_engineering")
    c.add_argument("--source", help="Optional notes/article/code file to build the lesson from")
    c.add_argument("--out", default=str(ROOT / "output"))
    c.set_defaults(fn=cmd_create)

    r = sub.add_parser("render", help="Re-render outputs from a package.json (no API calls)")
    r.add_argument("package")
    r.add_argument("--out", default=str(ROOT / "output"))
    r.set_defaults(fn=cmd_render)

    ap = sub.add_parser("approve", help="Mark a reviewed package as approved")
    ap.add_argument("folder")
    ap.add_argument("--by", required=True)
    ap.add_argument("--force", action="store_true")
    ap.set_defaults(fn=cmd_approve)

    dsa = sub.add_parser("dsa", help="DSA challenge + walkthrough carousels").add_subparsers(dest="dsa_cmd", required=True)
    d = dsa.add_parser("next", help="Show the next pattern on the roadmap")
    d.add_argument("--classic", action="store_true")
    d.set_defaults(fn=cmd_dsa_next)
    d = dsa.add_parser("series", help="Inspect or render the DSA150 calendar")
    d.add_argument("day",type=int,nargs="?")
    d.add_argument("--render",action="store_true")
    d.add_argument("--through",type=int)
    d.add_argument("--out",default=str(ROOT/"output"/"season"))
    d.set_defaults(fn=cmd_series)
    d = dsa.add_parser("create", help="Generate the next challenge")
    d.add_argument("--pattern")
    d.add_argument("--difficulty", choices=["Easy", "Medium", "Hard"])
    d.add_argument("--problem", help="A specific problem to use (describe it in a few words)")
    d.add_argument("--out", default=str(ROOT / "output"))
    d.set_defaults(fn=cmd_dsa_create)
    d = dsa.add_parser("prompt", help="No API key: write a prompt to paste into claude.ai")
    d.add_argument("--pattern"); d.add_argument("--difficulty", choices=["Easy", "Medium", "Hard"])
    d.add_argument("--problem")
    d.set_defaults(fn=cmd_dsa_prompt)
    d = dsa.add_parser("import", help="No API key: import Claude's JSON reply, test it, render it")
    d.add_argument("reply"); d.add_argument("--number", type=int)
    d.add_argument("--out", default=str(ROOT / "output"))
    d.set_defaults(fn=cmd_dsa_import)
    d = dsa.add_parser("render", help="Re-render from package.json (no API calls)")
    d.add_argument("package")
    d.add_argument("--out", default=str(ROOT / "output"))
    d.set_defaults(fn=cmd_dsa_render)
    d = dsa.add_parser("winners", help="Set winners and re-render the walkthrough")
    d.add_argument("folder")
    d.add_argument("--first"); d.add_argument("--clearest"); d.add_argument("--boss")
    d.set_defaults(fn=cmd_dsa_winners)
    d = dsa.add_parser("approve", help="Approve a reviewed package")
    d.add_argument("folder"); d.add_argument("--by", required=True); d.add_argument("--force", action="store_true")
    d.set_defaults(fn=cmd_dsa_approve)

    ig = sub.add_parser("ig", help="Instagram auto-posting").add_subparsers(dest="ig_cmd", required=True)
    g = ig.add_parser("check", help="Test your Instagram token and show the posting quota")
    g.set_defaults(fn=cmd_ig_check)
    g = ig.add_parser("schedule", help="Queue an episode's posts")
    g.add_argument("folder")
    g.add_argument("--at", nargs="+", help="One time per post, e.g. '2026-12-05 19:00' tomorrow +3d")
    g.set_defaults(fn=cmd_ig_schedule)
    g = ig.add_parser("queue", help="Show the posting schedule")
    g.set_defaults(fn=cmd_ig_queue)
    g = ig.add_parser("publish-due", help="Post everything whose time has come")
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--all",action="store_true")
    g.set_defaults(fn=cmd_ig_publish_due)
    g = ig.add_parser("refresh-token", help="Get a fresh 60-day token")
    g.add_argument("--raw", action="store_true", help=argparse.SUPPRESS)
    g.set_defaults(fn=cmd_ig_refresh)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
