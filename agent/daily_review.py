"""Daily private review. The bot has no Instagram credentials in its workflow step."""
import json
import os
from datetime import datetime, time
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

from .config import configured_handle
from .dsa import season
from .instagram import queue
from .instagram.review import fingerprint
from .telegram_bot import Bot, seal

IST = ZoneInfo("Asia/Kolkata")
BUTTONS = [[("Approve & schedule","approve"), ("Request changes","edit")],
           [("Regenerate","again"), ("Reject","reject"), ("Skip today","skip")]]
LIMITS = {"title":65,"question":190,"hint":130,"answer":210,"twist":130,"caption":950}
HELP = ("Send replacement wording on one line, for example /title A party with 190 selfies. "
        "You can also use /question, /hint, /answer, /twist or /caption. "
        "Send /preview to return to review. Only enter text intended for publication.")


def reviewers():
    ids = {int(x.strip()) for x in os.environ["TELEGRAM_REVIEWER_IDS"].split(",")}
    if not ids or min(ids)<=0:
        raise ValueError("Only private reviewer IDs are supported")
    return sorted(ids)


def state_path():
    return queue.ROOT/"data"/"review.enc"


def read_state(token):
    path = state_path()
    return json.loads(seal(token).decrypt(path.read_bytes())) if path.exists() else {}


def save_state(token, state):
    path = state_path()
    if state == read_state(token):
        return
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(seal(token).encrypt(json.dumps(state).encode()))
    tmp.replace(path)


def settings():
    handle = configured_handle().lstrip("@").lower()
    if not handle:
        raise ValueError("Configure the Instagram account")
    return handle


def may_publish(entry, now):
    """A legacy batch, expired review, changed schedule or wrong account cannot authorize a daily."""
    if not entry.get("episode","").endswith("-dsa150") and not entry["id"].endswith(":daily"):
        return os.getenv("BS_TELEGRAM_ENABLED")!="true"
    local = now.astimezone(IST)
    return local.time() >= time(19) and approved_daily(entry, local.date())


def approved_daily(entry, day):
    """Check the approved draft independently of the publication clock."""
    if os.getenv("BS_TELEGRAM_ENABLED")!="true":
        return False
    state=read_state(os.environ["TELEGRAM_BOT_TOKEN"]).get("daily",{})
    return (state.get("status")=="approved" and state["reviewer"] in reviewers()
            and state["date"]==str(day) and state["handle"]==settings()
            and entry["id"]==season.slug(state["day"])+":daily"
            and entry["scheduled_at"]==state["at"] and state["fingerprint"]==entry["digest"]
            and entry.get("review")==state["nonce"])


def draft(s, root):
    """Regenerate from the versioned text. No reviewer input is executed."""
    from .dsa.blocks import render, Tag
    edits=s.get("edits",{})
    row={**season.lesson(s["day"]), **edits}
    slides=season.deck(row)
    version=s.get("version",0)
    if version:
        lead=["Would you bet on it?", "Spot the hidden rule.", "Trust your first guess?"][(version-1)%3]
        slides[0].blocks[0]=Tag(lead.upper())
        slides[0].says=["What could go wrong?", "Defend your guess.", "Check the smallest case."][(version-1)%3]
        slides[1].blocks[1].text=["Can you disprove your guess?", "What did you assume?", "Which case would you test?"][(version-1)%3]
    paths=[]
    for i,slide in enumerate(slides,1):
        path=root/f"slide_{i:02d}.jpg"
        render(slide,i,5,f"Day {s['day']:03d}").save(path,quality=91,subsampling=0)
        paths.append(path)
    caption=row.get("caption",season.caption(row))
    return paths,caption,fingerprint(paths,caption)


def keyboard(s):
    return {"inline_keyboard":[[{"text":label,"callback_data":s["nonce"]+":"+action}
                                 for label,action in row] for row in BUTTONS]}


def private_sender(message, user):
    chat=message.get("chat",{})
    if chat.get("type")=="private" and not user.get("is_bot") and chat.get("id")==user.get("id"):
        return chat.get("id")


def stage(s,paths,caption):
    slug=season.slug(s["day"])
    items=queue.load()
    if any(e["episode"]==slug and e["status"] in ("publishing","uncertain","published") for e in items):
        raise ValueError("Resolve previous delivery before approval")
    if any(e["episode"]!=slug and e["scheduled_at"]==s["at"] for e in items):
        raise ValueError("Time is already reserved")
    dest=queue.ROOT/"publish"/slug/"daily"
    dest.mkdir(exist_ok=True,parents=True)
    images=[]
    for p in paths:
        shutil.copyfile(p,dest/p.name)
        images.append((dest/p.name).relative_to(queue.ROOT).as_posix())
    entry=dict(id=slug+":daily",episode=slug,order=0,images=images,caption=caption,
               scheduled_at=s["at"],status="pending",approved_by="Telegram reviewer",
               review=s["nonce"],digest=s["fingerprint"])
    queue.save([e for e in items if e["episode"]!=slug]+[entry])


class Review:
    def __init__(self,bot,now,trial=False):
        self.bot=bot
        self.now=now.astimezone(IST)
        self.trial=trial
        self.ids=reviewers()
        self.data=read_state(bot.token)
        self.key="trial" if trial else "daily"
        self.s=self.data.get(self.key,{})
        self.prefix="[TEST • no posting] " if trial else ""
        self.clock=self.now.time()

    def tell(self,text,**kwargs):
        for chat in self.ids:
            self.bot.message(chat,self.prefix+text,**kwargs)

    def preview(self):
        s=self.s
        with tempfile.TemporaryDirectory() as temp:
            paths,caption,key=draft(s,Path(temp))
            s.update(status="pending",nonce=secrets.token_hex(12),fingerprint=key,
                     handle=settings(),messages={},audience=self.ids)
            for chat in self.ids:
                self.bot.album(chat,paths)
                self.bot.message(chat,caption)
                text=(f"{self.prefix}Day {s['day']}/150 · @{s['handle']}\n"
                      f"{s['date']} · 7 PM IST\nReview all five slides and the caption above. "
                      "The first decision applies. Allow several minutes for processing.")
                msg=self.bot.message(chat,text,reply_markup=keyboard(s))
                s["messages"][str(chat)]=msg["message_id"]

    def callback(self,cb):
        s=self.s
        msg=cb.get("message",{})
        user=private_sender(msg,cb.get("from",{}))
        if user not in self.ids:
            return
        nonce,_,action=cb.get("data","").partition(":")
        if (s.get("status")!="pending" or s.get("nonce")!=nonce or
                s["messages"].get(str(user))!=msg.get("message_id")):
            return
        self.bot.acknowledge(cb["id"])
        if action=="approve":
            with tempfile.TemporaryDirectory() as temp:
                paths,caption,key=draft(s,Path(temp))
                if key!=s["fingerprint"] or s["handle"]!=settings():
                    self.tell("This draft changed. Review the new version before approving.")
                    self.preview()
                    return
                if not self.trial:
                    stage(s,paths,caption)
                s.update(status="approved",reviewer=user)
                s["receipt"]=False
        elif action in ("skip","reject"):
            s["status"]="skipped" if action=="skip" else "rejected"
            self.tell(f"Day {s['day']} {s['status']}. No post will go out.")
        elif action=="edit":
            s.update(status="editing",editor=user,after=msg["message_id"])
            self.tell("Posting is paused for changes. "+HELP)
        elif action=="again":
            s["version"]=s.get("version",0)%3+1
            self.preview()

    def message(self,msg):
        user=private_sender(msg,msg.get("from",{}))
        s=self.s
        if user not in self.ids or not msg.get("text"):
            return
        text=msg["text"].strip()
        if text=="/status":
            self.bot.message(user,self.prefix+f"Day {s['day']} · {s['status']}")
            return
        if s.get("status")!="editing" or user!=s["editor"] or msg["message_id"]<=s["after"]:
            return
        if text=="/preview":
            self.preview()
            return
        command,_,value=text.partition(" ")
        field=command[1:]
        value=value.strip()
        if not command.startswith("/") or not 1<=len(value)<=LIMITS.get(field,0) or "\n" in value:
            self.bot.message(user,"Enter a shorter single line. "+HELP)
            return
        old=s.get("edits",{})
        s["edits"]={**old,field:value}
        if field=="question":
            s["edits"].pop("caption",None)
        try:
            self.preview()
        except ValueError:
            s["edits"]=old
            s["status"]="editing"
            self.bot.message(user,"This text did not fit. Shorten it and try again.")

    def poll(self):
        updates=self.bot.updates(self.data.get("offset",0))
        for update in updates:
            if update["update_id"]<self.data.get("offset",0):
                continue
            if "callback_query" in update:
                self.callback(update["callback_query"])
            elif "message" in update:
                self.message(update["message"])
            self.data["offset"]=update["update_id"]+1

    def notify(self):
        s=self.s
        if s.get("status")!="approved":
            return
        item=next((e for e in queue.load() if e.get("review")==s["nonce"]),{})
        if item.get("status")=="published":
            self.tell(f"Day {s['day']} published. "+(item.get("permalink") or "Media ID "+item["media_id"]))
            s["status"]="published"
        elif item.get("status") in ("uncertain","publishing") and not s.get("warned"):
            self.tell("Delivery is unconfirmed. Check Instagram before retrying.")
            s["warned"]=True
        elif not s.get("receipt"):
            self.tell(f"Day {s['day']} approved for 7 PM IST. "
                      "Live delivery also requires the Instagram switch to be on.")
            s["receipt"]=True

    def tick(self):
        today=self.now.date()
        n=1 if self.trial else (today-season.START).days+1
        self.notify()
        if not 1<=n<=150 or (not self.trial and self.clock<time(9)):
            return
        if self.s.get("date")!=str(today):
            self.s=self.data[self.key]=dict(day=n,date=str(today),status="ready",
                at=datetime.combine(today,time(19),IST).isoformat(),reminded=0)
        s=self.s
        if not self.trial and self.clock>=time(19):
            if s["status"] in ("ready","pending","editing"):
                s["status"]="expired"
                self.tell(f"Day {n} closed without approval. Nothing will publish.")
            return
        if not self.trial and self.clock<time(9,5):
            if s["status"]=="ready":
                with tempfile.TemporaryDirectory() as temp:
                    draft(s,Path(temp))
            return
        if s["status"] in ("pending", "approved") and s.get("handle") != settings():
            if s["status"] == "approved" and not self.trial:
                items = queue.load()
                previous = [e for e in items if e.get("review") == s["nonce"]]
                if len(previous) != 1 or previous[0]["status"] != "pending":
                    raise RuntimeError("Check the old delivery before requesting a new review")
                previous[0]["status"] = "superseded"
                queue.save(items)
            s.pop("reviewer", None)
            s.pop("receipt", None)
            s["status"] = "ready"
            self.tell(f"Account changed to @{settings()}. Review the updated slides and caption below. The old approval no longer applies.")
        if s["status"]=="ready" or (s["status"] in ("pending","editing") and s["audience"]!=self.ids):
            self.preview()
            s["reminded"]=self.reminder_slot()
        self.poll()
        if self.trial:
            self.notify()
        if not self.trial and s["status"] in ("pending","editing") and self.reminder_slot()>s["reminded"]:
            s["reminded"]=self.reminder_slot()
            self.tell(f"Day {n} still needs your review. Use the latest buttons or finish your edits before 7 PM IST.")

    def reminder_slot(self):
        return 18 if self.clock>=time(18) else 14 if self.clock>=time(14) else 0

    def run(self):
        self.tick()
        save_state(self.bot.token,self.data)


def main():
    bot=Bot(os.environ["TELEGRAM_BOT_TOKEN"])
    mode=sys.argv[1]
    if mode in ("trial","identify") and os.getenv("BS_TELEGRAM_ENABLED")=="true":
        raise ValueError("Disable daily polling before testing this dedicated bot")
    if mode=="identify":
        for u in bot.updates(0):
            m=u.get("message",{})
            user=private_sender(m,m.get("from",{}))
            if user and m.get("text")=="/start":
                bot.message(user,f"Your private Telegram ID is {user}. Only the repository owner can enable review access.")
        return
    if mode not in ("trial","daily","notify"):
        raise ValueError("Unknown review mode")
    review=Review(bot,datetime.now(IST),trial=mode=="trial")
    if mode=="notify":
        review.notify()
        save_state(bot.token,review.data)
    else:
        review.run()


if __name__=="__main__":
    main()
