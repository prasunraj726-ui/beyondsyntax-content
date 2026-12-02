"""DSA mode: pattern → problem → tested solution → review → two carousels + captions."""
from __future__ import annotations

import json
from pathlib import Path

from .. import config
from ..schemas import Review
from . import prompts, roadmap
from .schemas import DSAPackage, DSAProblem
from .slides import challenge_slides, render_deck, walkthrough_slides
from .verify import failure_report, verify


def _pj(p: DSAProblem) -> str:
    return json.dumps(p.model_dump(), indent=2, ensure_ascii=False)


def create(pattern: str | None = None, difficulty: str | None = None, problem: str | None = None,
           log=print) -> DSAPackage:
    from ..llm import LLM

    state = roadmap.load()
    slot_pattern, slot_diff = roadmap.next_slot(state)
    pattern, difficulty = pattern or slot_pattern, difficulty or slot_diff
    number = state["next_number"]
    writer, reviewer = LLM(config.MODEL), LLM(config.REVIEW_MODEL, max_tokens=4000)

    log(f"[1/4] Writing Challenge #{number:03d}: {pattern} · {difficulty} ...")
    p = writer.structured(prompts.SYSTEM, prompts.CREATE.format(
        number=number, pattern=pattern, difficulty=difficulty,
        problem_line=f"Problem to use: {problem}" if problem else "",
        previous=", ".join(roadmap.previous_titles(state)) or "none"), DSAProblem, "save_problem")
    p.number = number

    # Test-driven fix loop
    for attempt in range(3):
        v = verify(p)
        log(f"[2/4] Running solution against tests: {v['summary']}")
        if v["passed"] or attempt == 2:
            break
        log("      Fixing ...")
        p = writer.structured(prompts.SYSTEM, prompts.FIX.format(report=failure_report(v), problem_json=_pj(p)),
                              DSAProblem, "save_problem")
        p.number = number
    pkg = DSAPackage(problem=p, verification=v)
    if not v["passed"]:
        pkg.status = "needs_human_fix"
        log("      Tests still failing: marked needs_human_fix.")
        return pkg

    # Independent review, one revision if needed
    for attempt in range(2):
        log(f"[3/4] Reviewing with {config.REVIEW_MODEL} ...")
        r = reviewer.structured(prompts.REVIEW_SYSTEM, prompts.REVIEW.format(
            verification=v["summary"], problem_json=_pj(pkg.problem)), Review, "submit_review")
        pkg.reviews.append(r.model_dump() | {"total": r.total})
        log(f"      score {r.total}/100, blocking: {len(r.blocking_issues)}")
        if r.passed(config.PASS_THRESHOLD) or attempt == 1:
            break
        fb = "\n".join([f"BLOCKING: {b}" for b in r.blocking_issues] + [f"- {x}" for x in r.suggestions])
        fixed = writer.structured(prompts.SYSTEM, prompts.FIX.format(
            report="Reviewer feedback:\n" + fb, problem_json=_pj(pkg.problem)), DSAProblem, "save_problem")
        fixed.number = number
        v2 = verify(fixed)
        if v2["passed"]:
            pkg.problem, pkg.verification = fixed, v2
    last = Review.model_validate(pkg.reviews[-1])
    pkg.status = "awaiting_approval" if last.passed(config.PASS_THRESHOLD) else "needs_human_fix"
    log("[4/4] Done.")
    return pkg


# ------------------------------------------------------------------ outputs
def captions(pkg: DSAPackage) -> str:
    p = pkg.problem
    n = f"#{p.number:03d}"
    tag = p.pattern.lower().replace(" & ", "").replace(" ", "").replace(":", "").replace("/", "")
    tags = f"#dsa #leetcode #codinginterview #algorithms #{tag} #datastructures #placementprep #beyondsyntax"
    lv = "\n".join(f"{e} {q}" for e, q in zip(("1️⃣", "2️⃣", "3️⃣"), p.levels))
    rel = "\n".join(f"→ {r}" for r in p.related)
    va = "\n".join(f"- L{i}: {a}" for i, a in enumerate(p.level_answers, 1))
    return f"""# DSA Challenge {n}: {p.title}

Status: **{pkg.status}** · Tests: {pkg.verification.get('summary', 'not run')}

## Post 1: Challenge caption

DSA Challenge {n} · {p.difficulty} · {p.pattern} 🧩

{p.hook}

{p.story}

Swipe for 2 hints 👉

💬 Pick your level and answer in the comments:
{lv}

🏆 First full solve gets a shout-out on tomorrow's post. Clearest explanation picks the next challenge.

{tags}

## Post 2: Walkthrough caption

Challenge {n}, fully explained 🧠

The trap: {p.trap.wrong_idea} → {p.trap.why_fails}

Swipe to see it in real life, the core concepts, a step-by-step trace, the code and what interviewers ask next.

💡 {p.key_insight}

Same pattern, other problems:
{rel}

💾 Save this for your interview prep.

{tags}

## Answer key (don't post until the walkthrough)

{va}

Time {p.time_complexity} · Space {p.space_complexity}

## Before you post

- [ ] Read every slide once; check the trace numbers against the example
- [ ] Run the code yourself: tests already passed, but you are the final check
- [ ] Set winners: `python run.py dsa winners output/dsa/{p.number:03d}-{p.slug} --first @x --clearest @y --boss @z`
"""


def post_captions(pkg: DSAPackage, n_walkthrough_parts: int) -> dict[str, str]:
    """Plain captions, ready for the Instagram API (max 2,200 chars, max 30 hashtags)."""
    p = pkg.problem
    n = f"#{p.number:03d}"
    tag = "".join(ch for ch in p.pattern.lower() if ch.isalnum())
    tags = f"#dsa #leetcode #codinginterview #algorithms #{tag} #datastructures #placementprep #beyondsyntax"
    lv = "\n".join(f"{e} {q}" for e, q in zip(("1️⃣", "2️⃣", "3️⃣"), p.levels))
    rel = "\n".join(f"→ {r}" for r in p.related)
    caps = {"challenge": f"""DSA Challenge {n} · {p.difficulty} · {p.pattern} 🧩

{p.hook}

{p.story}

Swipe for 2 hints 👉

💬 Pick your level and answer in the comments:
{lv}

🏆 First full solve gets a shout-out on the walkthrough post. Clearest explanation picks the next challenge.

{tags}"""}
    w1 = f"""Challenge {n}, fully explained 🧠{" (Part 1 of 2)" if n_walkthrough_parts > 1 else ""}

The trap: {p.trap.wrong_idea}. {p.trap.why_fails}

Swipe to see it in real life, the core concepts and a step-by-step trace.

💡 {p.key_insight}
{chr(10) + "Part 2 (the code + interview follow-ups) is the next post." if n_walkthrough_parts > 1 else ""}
💾 Save this for your interview prep.

{tags}"""
    caps["walkthrough_1"] = w1
    if n_walkthrough_parts > 1:
        caps["walkthrough_2"] = f"""Challenge {n}, Part 2: let's code it 💻

{p.time_complexity} time · {p.space_complexity} space. {p.complexity_why}

Same pattern, other problems:
{rel}

Plus: what interviewers ask next, and this round's winners 🏆

💾 Save this. Part 1 (the concepts) is the post before this.

{tags}"""
    for k, v in caps.items():
        if len(v) > 2200:
            caps[k] = v[:2150].rsplit("\n", 1)[0] + "\n\n" + tags
    return caps


def _export_jpegs(pngs: list[Path], out_dir: Path) -> list[Path]:
    """Instagram's API accepts JPEG only (max 8 MB)."""
    from PIL import Image
    out_dir.mkdir(parents=True, exist_ok=True)
    jpgs = []
    for p in pngs:
        j = out_dir / (p.stem + ".jpg")
        Image.open(p).convert("RGB").save(j, "JPEG", quality=92, optimize=True, progressive=False)
        jpgs.append(j)
    return jpgs


def render_all(pkg: DSAPackage, out: Path) -> dict:
    """Render every post. Returns {post_name: [jpg paths]} in posting order."""
    import shutil
    from .slides import split_walkthrough
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("[0-9]_*"):
        if old.is_dir():
            shutil.rmtree(old)
    state = roadmap.load()
    series = f"#{pkg.problem.number:03d}"
    nxt = roadmap.next_label(state) if state["next_number"] > pkg.problem.number else \
        f"Challenge #{pkg.problem.number + 1:03d} drops soon"
    parts = split_walkthrough(pkg, walkthrough_slides(pkg, nxt))
    decks = {"challenge": challenge_slides(pkg.problem)}
    for i, part in enumerate(parts, 1):
        decks[f"walkthrough_{i}"] = part
    posts = {}
    for i, (name, specs) in enumerate(decks.items(), 1):
        folder = out / f"{i}_{name}"
        pngs = render_deck(specs, folder / "png", "slide", series)
        posts[name] = _export_jpegs(pngs, folder)
        shutil.rmtree(folder / "png")
    caps = post_captions(pkg, len(parts))
    (out / "package.json").write_text(pkg.model_dump_json(indent=2), encoding="utf-8")
    (out / "posts.json").write_text(json.dumps(
        {name: {"images": [str(p.relative_to(out)) for p in imgs], "caption": caps[name]}
         for name, imgs in posts.items()}, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "CAPTIONS.md").write_text(captions(pkg), encoding="utf-8")
    return posts
