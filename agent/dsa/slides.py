"""Turn a DSAProblem into two slide decks: the challenge post and the walkthrough post."""
from __future__ import annotations

import ast
import json
from pathlib import Path

from .blocks import (PriceRow, Body, Callout, Cards, Kicker, Mapping, Meter, Mono, SlideSpec, Spacer, Tag,
                     Title, render, INK)
from .schemas import DSAPackage, DSAProblem


def param_names(p: DSAProblem) -> list[str]:
    try:
        for node in ast.walk(ast.parse(p.solution_code)):
            if isinstance(node, ast.FunctionDef) and node.name == p.function_name:
                return [a.arg for a in node.args.args if a.arg != "self"]
    except SyntaxError:
        pass
    return [f"arg{i}" for i in range(len(p.example.args))]


def example_text(p: DSAProblem) -> str:
    names = param_names(p)
    lines = [f"{n} = {json.dumps(v, ensure_ascii=False)}" for n, v in zip(names, p.example.args)]
    return "\n".join(lines) + f"\n→ {json.dumps(p.example.expected, ensure_ascii=False)}"


def _say(p, key, default=""):
    return p.bit_says.get(key, default)


def challenge_slides(p: DSAProblem) -> list[SlideSpec]:
    n = f"#{p.number:03d}"
    rules = "rules:\n" + "\n".join(f"  •  {r}" for r in p.rules)
    slides = [
        SlideSpec([Kicker(f"DSA Challenge {n}"), Meter(p.difficulty, p.pattern, "Interview classic"),
                   Title(p.title, size=96), Body(p.hook, size=42, color=INK)],
                  mood="curious", says=_say(p, "cover", "Think you can crack this?")),
        SlideSpec([Tag("THE PROBLEM", "accent"), Body(p.story, size=40, color=INK),
                   Mono(example_text(p) + "\n\n" + rules, label="example"),
                   Callout(f"What goes wrong? {p.trap.wrong_idea}.", color="red", label="trap alert")],
                  mood="shocked", says=_say(p, "problem", "Careful, there's a trap!")),
    ]
    if p.slug == "two-snacks" and len(p.example.args[0]) == 4:
        slides[0].blocks.append(PriceRow(p.example.args[0]))
    for i, (hint, vis) in enumerate(zip(p.hints, p.hint_visuals + [None, None]), 1):
        blocks = [Tag(f"HINT {i}", "warn", right=f"{i} / 2"), Body(hint, size=46, color=INK, bold_lead=False)]
        if vis:
            blocks.append(Mono(vis, size=34))
        slides.append(SlideSpec(blocks, mood="hint" if i == 1 else "thinking",
                                says=_say(p, f"hint{i}", "Psst... hint incoming")))
    slides.append(SlideSpec(
        [Tag("YOUR MOVE", "good"), Title("Pick your level.", size=80),
         Cards([("L1", p.levels[0], None, "good"), ("L2", p.levels[1], None, "warn"),
                ("L3", p.levels[2], None, "accent")]),
         Callout("Share your reasoning so others can learn from it.", color="accent2",
                 label="Discussion")],
        mood="celebrate", says=_say(p, "levels", "Drop your answer below!"), footer_cta="Comment your level  ↓"))
    return slides


def walkthrough_slides(pkg: DSAPackage, next_label: str = "") -> list[SlideSpec]:
    p = pkg.problem
    n = f"#{p.number:03d}"
    rl = p.real_life
    s: list[SlideSpec] = [
        SlideSpec([Kicker(f"Challenge {n} · Explained"), Meter(p.difficulty, p.pattern),
                   Title(f"{p.title} Solved.", size=90),
                   Body("The trap → real life → concepts → step by step → code → what interviewers ask next.",
                        size=40, color=INK, bold_lead=False)],
                  mood="aha", says=_say(p, "w_cover", "Let's crack it together!")),
        SlideSpec([Tag("THE TRAP", "red"), Title("Why the obvious idea fails", size=74),
                   Mono(f"{p.trap.wrong_idea}" + (f"\n→ {p.trap.trap_output}   ✗" if p.trap.trap_output else ""),
                        label="tempting"),
                   Body(p.trap.why_tempting, bold_lead=False),
                   Callout(p.trap.why_fails, color="red", label="why it fails")],
                  mood="shocked", says=_say(p, "trap", "Most people fall here!")),
        SlideSpec([Tag("REAL LIFE", "good"), Title(rl.title, size=84),
                   Body(rl.scenario, size=44, color=INK, bold_lead=False)],
                  mood="thinking", says=_say(p, "real_life", "You've seen this before!")),
        SlideSpec([Tag("REAL LIFE", "good", right="the mapping"), Title("Same idea, two worlds", size=74),
                   Mapping([(m.code, m.life) for m in rl.mapping])],
                  mood="aha", says="Now it clicks, right?"),
    ]
    for i, c in enumerate(p.concepts, 1):
        b = [Tag(f"CONCEPT {i}", "accent2"), Title(c.title, size=74), Body(c.explanation, bold_lead=False)]
        if c.visual:
            b.append(Mono(c.visual, size=30))
        s.append(SlideSpec(b, mood="thinking" if i % 2 else "aha", says=_say(p, "concept", "Here's the big idea")))
    for i, st in enumerate(p.steps, 1):
        b = [Tag(f"STEP {i}", "warn", right=f"{i} of {len(p.steps)}"), Title(st.title, size=74),
             Body(st.explanation, bold_lead=False)]
        if st.trace:
            b.append(Mono(st.trace, size=30, label="trace"))
        s.append(SlideSpec(b, mood="hint", says=_say(p, "step", "Follow along, step by step")))
    s += [
        SlideSpec([Tag("IN CODE", "accent2"), Mono(p.solution_code, size=28, label="python"),
                   Body(f"Tested on {1 + len(p.tests)} cases, including edge cases.", size=30, bold_lead=False)],
                  mood="curious", says=_say(p, "code", "Short and sweet!")),
        SlideSpec([Tag("COMPLEXITY", "good"), Title("How fast? How much memory?", size=70),
                   Cards([("T", f"Time: {p.time_complexity}", None, "good"),
                          ("S", f"Space: {p.space_complexity}", None, "accent2")]),
                   Body(p.complexity_why, bold_lead=False),
                   Callout(p.key_insight, color="warn", label="remember this")],
                  mood="aha", says=_say(p, "complexity", "Save this one!")),
        SlideSpec([Tag("THINK BIGGER", "accent"), Title("Where this idea lives", size=74),
                   Kicker("In real systems", "good"),
                   Cards([(str(i), u, None, "good") for i, u in enumerate(rl.where_it_is_used, 1)]),
                   Kicker("Same pattern, other problems", "accent2"),
                   Body("\n".join(f"→ {r}" for r in p.related), size=34, color=INK, bold_lead=False)],
                  mood="curious", says=_say(p, "connections", "It's everywhere once you see it")),
        SlideSpec([Tag("INTERVIEW FOLLOW-UPS", "warn"), Title("What they ask next", size=74),
                   Cards([(f"Q{i}", f.question, f.answer, "warn") for i, f in enumerate(p.followups, 1)])],
                  mood="thinking", says="Be ready for these!"),
    ]
    w = pkg.winners
    def who(h, label):
        return (h, label, "good") if h else ("Unclaimed", label + ": be first next time", "accent2")
    rows = [who(w.first_solve, "First full solve"), who(w.clearest, "Clearest explanation"), who(w.boss, "Boss-level proof")]
    if not any(w.model_dump().values()):
        s.append(SlideSpec([Tag("QUICK CHECK", "good"), Title("Can you explain it?", size=80),
                            Cards([(str(i),q,None,"accent") for i,q in enumerate(p.levels,1)])],
                           mood="celebrate", says="Try without looking back!", footer_cta="Save for practice"))
        return s
    s.append(SlideSpec(
        [Tag("HALL OF ENGINEERS", "good"), Title("Solved by", size=92),
         Cards([(b, t, sub, c) for b, (t, sub, c) in zip(("1", "2", "3"), rows)]),
         Callout(next_label or "Next challenge drops soon. Turn on notifications.", color="accent", label="up next")],
        mood="celebrate", says=_say(p, "solved", "You all rock!"), footer_cta="Save this for later"))
    return s


IG_MAX = 10  # Instagram API carousel limit


def split_walkthrough(pkg: DSAPackage, specs: list[SlideSpec]) -> list[list[SlideSpec]]:
    """Instagram's API allows 10 images per carousel. Split before the code slide if needed:
    Part 1 = understand it, Part 2 = code it (with its own cover)."""
    if len(specs) <= IG_MAX:
        return [specs]
    p = pkg.problem
    code_idx = next(i for i, sp in enumerate(specs)
                    if any(isinstance(b, Tag) and b.text == "IN CODE" for b in sp.blocks))
    part1 = specs[:code_idx]
    part1[-1].footer_cta = "Part 2: the code  →  next post"
    cover2 = SlideSpec([Kicker(f"Challenge #{p.number:03d} · Part 2"), Meter(p.difficulty, p.pattern),
                        Title("From idea to Python.", size=96),
                        Body("Code → complexity → where it's used → interview questions.",
                             size=40, color=INK, bold_lead=False)],
                       mood="aha", says="Part 1 done? Let's go!")
    part2 = [cover2] + specs[code_idx:]
    if max(len(part1), len(part2)) > IG_MAX: raise ValueError("Too many slides")
    return [part1, part2]


def render_deck(specs: list[SlideSpec], out_dir: Path, prefix: str, series: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, spec in enumerate(specs, 1):
        path = out_dir / f"{prefix}_{i:02d}.png"
        render(spec, i, len(specs), series).save(path, optimize=True)
        paths.append(path)
    return paths
