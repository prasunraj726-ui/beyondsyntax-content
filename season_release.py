"""Create an offline study guide or prepare a reviewed publication batch."""
import argparse
import json
from pathlib import Path
from datetime import datetime
from agent.dsa import season
from agent.instagram import queue
from agent.instagram.review import inspect_episode, digest


def guide(out):
    template=Path(__file__).parent/"agent/templates/season.html"
    data=json.dumps(season.calendar(),ensure_ascii=False).replace("</","<\\/")
    Path(out).write_text(template.read_text(encoding="utf8").replace("__DATA__",data),encoding="utf8")


def batch(first,last,out,approval="",reviewer=""):
    if not 1<=first<=last<=150 or last-first>=7:
        raise ValueError("Choose one to seven consecutive days")
    key=season.build(first,last,out)
    times=[queue.parse_when(season.lesson(n)["date"]+" 19:00") for n in range(first,last+1)]
    schedule="\n".join(f"{season.slug(i)}   {t.isoformat()}" for i,t in enumerate(times,first))
    key=digest([key, schedule])
    report=f"Review code   {key}\n\n{schedule}\n"
    (out/"REVIEW.txt").write_text(report,encoding="utf8")
    print(report)
    if not approval:
        return
    if approval!=key or not reviewer.strip():
        raise ValueError("Review the exact batch before scheduling")
    if times[0]<=datetime.now(queue.TZ):
        raise ValueError("Only future posts are allowed")
    occupied={datetime.fromisoformat(e["scheduled_at"]) for e in queue.load()}
    if occupied.intersection(times):
        raise ValueError("A time is already booked")
    for i,t in enumerate(times,first):
        folder=out/season.slug(i)
        pkg,_,pkg.approval_digest,_=inspect_episode(folder)
        pkg.status="approved"
        pkg.approved_by=f"{reviewer} @ {datetime.now(queue.TZ).isoformat()}"
        (folder/"package.json").write_text(pkg.model_dump_json(indent=2),encoding="utf8")
        queue.schedule(folder,[t])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--guide")
    parser.add_argument("--first",type=int,default=1)
    parser.add_argument("--last",type=int,default=7)
    parser.add_argument("--out",type=Path,default=Path("output/batch"))
    parser.add_argument("--approval",default="")
    parser.add_argument("--reviewer",default="")
    args=parser.parse_args()
    if args.guide:
        guide(args.guide)
    else:
        batch(args.first,args.last,args.out,args.approval,args.reviewer)
