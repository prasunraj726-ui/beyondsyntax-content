"""150 self-contained carousels. No model calls or solution execution."""
from datetime import date, timedelta
from functools import lru_cache
import json
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Literal

START = date(2027, 1, 1)
SOURCE = Path(__file__).with_suffix(".tsv")
PRACTICE = [
    "Trace a tiny example on paper. Mark the first decision that matters.",
    "Write pseudocode. Give a test where the obvious shortcut fails.",
    "Implement a small example. Check its output against a hand trace.",
    "Explain the rule to a friend. Ask them to change one condition.",
    "Write two tests, one ordinary and one at a boundary. Predict both outputs.",
    "Compare two approaches. Count their steps and their extra storage.",
    "Without notes, solve again and explain what made your first guess tempting.",
]


class Daily(BaseModel):
    series: Literal["DSA150"] = "DSA150"
    day: int = Field(ge=1, le=150)
    status: Literal["awaiting_approval","approved"] = "awaiting_approval"
    approved_by: str | None = None
    approval_digest: str | None = None


@lru_cache
def calendar():
    rows = []
    for n, line in enumerate(SOURCE.read_text(encoding="utf-8-sig").splitlines(), 1):
        unit, concept, title, question, hint, answer, twist = line.split("\t")
        if not all(x.strip() for x in line.split("\t")):
            raise ValueError(f"Incomplete day {n}")
        mode = ("Mock interview" if n >= 144 else "Weekly review" if n % 7 == 0
                else "Guided" if n <= 29 else "Practice" if n <= 79 else "Independent")
        practice = ("Take 25 minutes. Clarify the goal, code or trace your approach, test an edge case and defend the cost."
                    if n >= 144 else PRACTICE[(n-1)%7])
        rows.append(dict(day=n, date=str(START+timedelta(days=n-1)), unit=unit, concept=concept,
                         title=title, question=question, hint=hint, answer=answer, twist=twist,
                         mode=mode, practice=practice, recall=[n-i for i in (1,7,21) if n>i]))
    if len(rows)!=150 or any(len({r[k] for r in rows})!=150 for k in ("title","question")):
        raise ValueError("Expected 150 distinct lessons")
    return rows


def lesson(n):
    if not 1<=n<=150:
        raise ValueError("Choose day 1 through 150")
    return calendar()[n-1]


def slug(n):
    return f"{n:03d}-dsa150"


def upcoming():
    from ..instagram.queue import load
    booked = {e["episode"] for e in load() if e.get("status") in ("pending","published","publishing","uncertain")}
    return next((r for r in calendar() if slug(r["day"]) not in booked), None)


def caption(r):
    n=r["day"]
    recall=", ".join(str(i) for i in r["recall"])
    revisit = f"From memory, explain the key decision from these days — {recall}." if recall else "Save your first prediction for tomorrow."
    follow = f"Tomorrow · {lesson(n+1)['title']}" if n<150 else "Return to the problem you most confidently got wrong."
    return (f"Day {n}/150 · {r['title']}\n\n{r['question']}\n\n"
            "Write a prediction and rate your confidence before you swipe.\n\n"
            f"Practice · {r['practice']}\n\n{revisit}\n\n{follow}\n\n"
            "#BeyondSyntax #150DaysOfDSA #CodingInterview #ProblemSolving")


def deck(r):
    from .blocks import SlideSpec, Tag, Title, Body, Callout, Kicker, INK
    n=r["day"]
    recall=r["recall"]
    memory = (f"Day {recall[-1]} · {lesson(recall[-1])['title']}. What was your key decision?"
              if recall else "Tomorrow, explain this answer from memory.")
    check = ["What assumption are you making?", "Which detail could prove you wrong?",
             "What is the smallest test you can run?", "What would change your mind?"][(n-1)%4]
    action = ["Share a counterexample.", "Explain your first instinct.", "Which clue changed your mind?",
              "Compare answers with a friend."][(n-1)%4]
    return [
        SlideSpec([Kicker("150 Days of DSA"),Title(r["title"],size=79),
                   Body(r["question"],size=41,color=INK,bold_lead=False)],
                  "curious","Make a prediction first."),
        SlideSpec([Tag("01   PREDICT"),Title(check,size=68),
                   Body(r["practice"],size=38),
                   Callout("Guessing    /    Fairly sure    /    Certain",label="Confidence before the hint")],
                  "thinking","Keep your first answer."),
        SlideSpec([Tag("02   CHECK","warn"),Title("Need a clue?",size=78),
                   Body(r["hint"],size=45,color=INK,bold_lead=False),
                   Callout("Would you keep your answer or change it? Name the reason.",label="Before the reveal",color="accent")],
                  "hint","Test it before you swipe."),
        SlideSpec([Tag("03   REVEAL","good"),Title(r["concept"],size=70),
                   Body(r["answer"],size=41,color=INK,bold_lead=False),
                   Callout("Compare your reasoning with the answer. Where did they first differ?",label="Reflect")],
                  "aha","Right answer, right reason?"),
        SlideSpec([Tag("04   TRY AGAIN"),Title("Change one rule.",size=72),
                   Body(r["twist"],size=43,color=INK,bold_lead=False),
                   Callout(memory,label="Memory check",color="accent2")],
                  "celebrate",action,footer_cta="Save for practice")]


def render_day(n, root):
    from .blocks import render
    from ..instagram.review import fingerprint
    r=lesson(n)
    folder=Path(root)/slug(n)
    sub=folder/"1_daily"
    sub.mkdir(parents=True,exist_ok=True)
    slides=deck(r)
    files=[]
    for i,spec in enumerate(slides,1):
        path=sub/f"slide_{i:02d}.jpg"
        render(spec,i,len(slides),f"Day {n:03d}").save(path,quality=91,subsampling=0)
        files.append(path)
    copy=caption(r)
    fingerprint(files,copy)
    posts={"daily":{"images":[f.relative_to(folder).as_posix() for f in files],"caption":copy}}
    (folder/"posts.json").write_text(json.dumps(posts,ensure_ascii=False,indent=2),encoding="utf8")
    (folder/"package.json").write_text(Daily(day=n).model_dump_json(indent=2),encoding="utf8")
    return folder


def build(first,last,out):
    from ..instagram.review import inspect_episode, digest
    if not 1<=first<=last<=150:
        raise ValueError("Invalid range")
    keys=[]
    for n in range(first,last+1):
        path=render_day(n,out)
        keys.append(inspect_episode(path)[2])
    return digest(keys)
