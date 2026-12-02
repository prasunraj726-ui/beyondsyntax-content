"""Topic -> canonical lesson -> review loop -> platform packages."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

from . import config, prompts
from .schemas import (CanonicalLesson, InstagramPackage, LinkedInPackage, Review,
                      WebsitePackage)

Status = Literal["draft", "needs_human_fix", "awaiting_approval", "approved"]


class ContentPackage(BaseModel):
    """Everything produced for one topic. Saved as package.json."""
    lesson_version: int = 1
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: Status = "draft"
    approved_by: Optional[str] = None
    canonical: CanonicalLesson
    reviews: list[Review] = []
    instagram: Optional[InstagramPackage] = None
    linkedin: Optional[LinkedInPackage] = None
    website: Optional[WebsitePackage] = None

    @property
    def latest_review(self) -> Optional[Review]:
        return self.reviews[-1] if self.reviews else None


def _lesson_json(lesson: CanonicalLesson) -> str:
    return json.dumps(lesson.model_dump(), indent=2, ensure_ascii=False)


def _format_feedback(review: Review) -> str:
    lines = [f"Score {review.total}/100"]
    lines += [f"BLOCKING: {i}" for i in review.blocking_issues]
    lines += [f"- {s}" for s in review.suggestions]
    return "\n".join(lines)


def run(topic: str, track: str, source_text: str | None = None, log=print) -> ContentPackage:
    from .llm import LLM

    writer = LLM(config.MODEL)
    reviewer = LLM(config.REVIEW_MODEL, max_tokens=4000)

    # 1. Canonical lesson
    source_block = ""
    if source_text:
        source_block = ("\nSource material (stay faithful to it; flag anything you think is wrong):\n"
                        f"<source>\n{source_text[:60000]}\n</source>\n")
    log(f"[1/4] Writing canonical lesson with {config.MODEL} ...")
    lesson = writer.structured(
        prompts.BRAND_SYSTEM,
        prompts.CANONICAL.format(topic=topic, track=track, source_block=source_block),
        CanonicalLesson, "save_canonical_lesson",
    )
    pkg = ContentPackage(canonical=lesson)

    # 2. Independent review + revision loop
    for round_no in range(config.MAX_REVISIONS + 1):
        log(f"[2/4] Reviewing (round {round_no + 1}) with {config.REVIEW_MODEL} ...")
        review = reviewer.structured(
            prompts.REVIEW_SYSTEM,
            prompts.REVIEW.format(lesson_json=_lesson_json(pkg.canonical)),
            Review, "submit_review",
        )
        pkg.reviews.append(review)
        log(f"      score {review.total}/100, blocking issues: {len(review.blocking_issues)}")
        if review.passed(config.PASS_THRESHOLD):
            break
        if round_no == config.MAX_REVISIONS:
            pkg.status = "needs_human_fix"
            log("      Did not pass after revisions; platform packages are still generated "
                "for editing, but the package is marked needs_human_fix.")
            break
        log("      Revising ...")
        pkg.canonical = writer.structured(
            prompts.BRAND_SYSTEM,
            prompts.REVISE.format(feedback=_format_feedback(review),
                                  lesson_json=_lesson_json(pkg.canonical)),
            CanonicalLesson, "save_canonical_lesson",
        )
        pkg.lesson_version += 1

    # 3. Platform adaptations (in parallel, all from the same canonical version)
    log("[3/4] Adapting for Instagram, LinkedIn and Website ...")
    lj = _lesson_json(pkg.canonical)
    jobs = {
        "instagram": (prompts.INSTAGRAM.format(lesson_json=lj), InstagramPackage, "save_instagram"),
        "linkedin": (prompts.LINKEDIN.format(lesson_json=lj, website=config.BRAND["website"]),
                     LinkedInPackage, "save_linkedin"),
        "website": (prompts.WEBSITE.format(lesson_json=lj), WebsitePackage, "save_website"),
    }
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name: pool.submit(writer.structured, prompts.BRAND_SYSTEM, p, s, t)
                   for name, (p, s, t) in jobs.items()}
        for name, fut in futures.items():
            result = fut.result()
            result.canonical_slug = pkg.canonical.slug  # enforce the link to the source lesson
            setattr(pkg, name, result)

    if pkg.status == "draft":
        pkg.status = "awaiting_approval"
    log("[4/4] Generation done.")
    return pkg
