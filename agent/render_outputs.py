"""Write every deliverable for a ContentPackage into one folder."""
from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import BRAND
from .pipeline import ContentPackage
from .render_carousel import render_instagram

TEMPLATES = Path(__file__).resolve().parent / "templates"
TRACK_LABEL = {"ai_engineering": "AI Engineering", "dsa": "DSA", "system_design": "System Design"}


def _jsonld(pkg: ContentPackage) -> str:
    L, web = pkg.canonical, pkg.website
    data = [
        {
            "@context": "https://schema.org",
            "@type": "LearningResource",
            "name": web.h1,
            "description": web.meta_description,
            "learningResourceType": "Tutorial",
            "educationalLevel": "Intermediate",
            "teaches": L.key_principle,
            "keywords": ", ".join(L.concept_tags),
            "url": f"{BRAND['website']}/lessons/{L.slug}",
            "publisher": {"@type": "Organization", "name": BRAND["name"]},
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": f.question,
                            "acceptedAnswer": {"@type": "Answer", "text": f.answer}}
                           for f in web.faqs],
        },
    ]
    # Escape "<" so content can never close the surrounding <script> tag.
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def render_website(pkg: ContentPackage, out: Path) -> Path:
    env = Environment(loader=FileSystemLoader(TEMPLATES),
                      autoescape=select_autoescape(["html", "j2"]))
    html = env.get_template("lesson.html.j2").render(
        L=pkg.canonical, web=pkg.website, brand=BRAND,
        track_label=TRACK_LABEL.get(pkg.canonical.track, pkg.canonical.track),
        jsonld=_jsonld(pkg),
    )
    path = out / "website" / f"{pkg.canonical.slug}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path


def render_instagram_text(pkg: ContentPackage, out: Path) -> Path:
    ig = pkg.instagram
    lines = [f"# Instagram: {pkg.canonical.title}", "",
             "## Caption", "", ig.caption, "", " ".join(f"#{h.lstrip('#')}" for h in ig.hashtags), "",
             "## Alt text", "", ig.alt_text, "", "## Carousel slides", ""]
    for i, s in enumerate(ig.slides, 1):
        lines.append(f"{i}. **[{s.kind}] {s.title}**" + (f"  \n   {s.body}" if s.body else ""))
        for o in s.options or []:
            lines.append(f"   - {o}")
    lines += ["", "## Story frames", ""]
    for i, f in enumerate(ig.story_frames, 1):
        opts = f" Sticker options: {', '.join(f.sticker_options)}" if f.sticker_options else ""
        lines.append(f"{i}. **{f.kind}**: {f.text}.{opts}")
    r = ig.reel_script
    lines += ["", "## Reel script", "", f"**Hook:** {r.hook_line}", ""]
    lines += [f"- {b}" for b in r.beats]
    lines += ["", "**On-screen text:** " + " / ".join(r.on_screen_text), "", f"**CTA:** {r.cta}", ""]
    path = out / "instagram" / "instagram.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def render_linkedin_text(pkg: ContentPackage, out: Path) -> Path:
    li = pkg.linkedin
    lines = [f"# LinkedIn: {pkg.canonical.title}", "", "## Post", "", li.post, "",
             f"_{len(li.post)} characters_", "", "## Poll", "", f"**{li.poll.question}**", ""]
    lines += [f"- {o}" for o in li.poll.options]
    lines += ["", "## Discussion prompt", "", li.discussion_prompt, "",
              "## First comment (link)", "", li.link_comment, "",
              "## Follow-up comment (post 24-48h later)", "", li.follow_up_comment, ""]
    path = out / "linkedin" / "linkedin.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def render_review(pkg: ContentPackage, out: Path) -> Path:
    lines = [f"# Review: {pkg.canonical.title}", "",
             f"Status: **{pkg.status}**  ", f"Lesson version: {pkg.lesson_version}", ""]
    for n, r in enumerate(pkg.reviews, 1):
        s = r.scores
        lines += [f"## Round {n}: {r.total}/100 {'PASS' if r.passed() else 'FAIL'}", "",
                  "| Criterion | Score |", "|---|---|",
                  f"| Technical accuracy | {s.technical_accuracy}/30 |",
                  f"| Learning value | {s.learning_value}/25 |",
                  f"| Curiosity & clarity | {s.curiosity_clarity}/20 |",
                  f"| Participation | {s.participation}/15 |",
                  f"| Next-lesson relevance | {s.next_lesson_relevance}/10 |", ""]
        if r.blocking_issues:
            lines += ["**Blocking issues**", ""] + [f"- {i}" for i in r.blocking_issues] + [""]
        if r.suggestions:
            lines += ["**Suggestions**", ""] + [f"- {i}" for i in r.suggestions] + [""]
    if pkg.canonical.uncertainty_notes:
        lines += ["## Verify before publishing", ""] + [f"- [ ] {u}" for u in pkg.canonical.uncertainty_notes] + [""]
    lines += ["## Human approval checklist", "",
              "- [ ] Every technical claim checked; code run locally",
              "- [ ] Social posts give a real insight on-platform (no bait)",
              "- [ ] Reveal is honest about what the symptom does and doesn't prove",
              "- [ ] Links, handle and next lesson are correct",
              "", "Approve with: `python run.py approve <this folder> --by <name>`", ""]
    path = out / "REVIEW.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def render_all(pkg: ContentPackage, out: Path) -> dict[str, list[Path]]:
    out.mkdir(parents=True, exist_ok=True)
    (out / "package.json").write_text(pkg.model_dump_json(indent=2), encoding="utf-8")
    result = {
        "review": [render_review(pkg, out)],
        "instagram": [render_instagram_text(pkg, out)]
                     + render_instagram(pkg.instagram, pkg.canonical.series, out / "instagram"),
        "linkedin": [render_linkedin_text(pkg, out)],
        "website": [render_website(pkg, out)],
    }
    return result
