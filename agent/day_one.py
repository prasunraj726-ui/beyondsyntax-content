"""One-time Jan 1 launch. Each workflow owns the normal delivery lock."""
from datetime import datetime, timedelta
import os
import subprocess
import sys
import time

from . import daily_review as review
from .instagram import queue
from .instagram.publisher import Instagram
from .telegram_bot import Bot, TelegramError

TARGET = datetime(2027, 1, 1, 19, tzinfo=review.IST)
HANDOFF = TARGET - timedelta(minutes=12)
STOP = TARGET + timedelta(minutes=5)
POST = "001-dsa150:daily"


def now():
    return datetime.now(review.IST)


def wait_until(at):
    while (remaining := (at - now()).total_seconds()) > 0:
        time.sleep(min(remaining, 60))


def decision():
    state = review.read_state(os.environ["TELEGRAM_BOT_TOKEN"]).get("daily", {})
    if state.get("date") != str(TARGET.date()) or state.get("day") != 1:
        raise RuntimeError("Expected today's existing Day 1 review")
    return state["status"]


def poll(until):
    if now().date() != TARGET.date() or os.getenv("BS_TELEGRAM_ENABLED") != "true":
        raise RuntimeError("Day 1 review is inactive")
    bot = Bot(os.environ["TELEGRAM_BOT_TOKEN"])
    while now() < until and decision() in ("ready", "pending", "editing"):
        try:
            review.Review(bot, now()).run()
            subprocess.run(["bash", ".github/save-review.sh"], check=True)
        except TelegramError:
            print("Temporary Telegram error. Retrying before cutoff.")
        if decision() == "approved":
            receipt = review.Review(bot, now())
            try:
                receipt.notify()
                review.save_state(bot.token, receipt.data)
                subprocess.run(["bash", ".github/save-review.sh"], check=True)
            except TelegramError:
                print("Approval saved. Receipt deferred.")
        if decision() in ("ready", "pending", "editing"):
            remaining = max(0, (until - now()).total_seconds())
            time.sleep(min(5 if remaining < 60 else 45, remaining))
    if decision() in ("skipped", "rejected", "expired", "published"):
        print("Review closed. No delivery.")
        return False
    return True


def checked_post():
    items = queue.load()
    if len(items) != 1 or items[0]["id"] != POST:
        raise RuntimeError("Expected only Day 1 in the launch queue")
    entry = items[0]
    if (entry["scheduled_at"] != TARGET.isoformat() or entry["status"] != "pending"
            or len(entry["images"]) != 5 or not review.approved_daily(entry, TARGET.date())):
        raise RuntimeError("Day 1 approval or schedule invalid")
    # Verify local image bytes and caption without contacting Instagram.
    if queue.publish_due(None, now=TARGET, dry_run=True) != [entry]:
        raise RuntimeError("Day 1 verification failed")
    return entry


class Prepared:
    def __init__(self, ig, entry):
        self.ig = ig
        self.urls = queue.image_urls(entry)
        self.caption = entry["caption"]
        self.parent = ig.prepare_carousel(self.urls, self.caption)

    def me(self):
        return self.ig.me()

    def publish_carousel(self, urls, caption, log):
        if not TARGET <= now() < STOP or (urls, caption) != (self.urls, self.caption):
            raise RuntimeError("Invalid release window or draft")
        return self.ig.publish_prepared(self.parent)


def deliver():
    if not HANDOFF <= now() < STOP or os.getenv("BS_LIVE") != "true":
        raise RuntimeError("Launch window closed or delivery disabled")
    entry = checked_post()
    ig = Instagram()
    if ig.me()["username"].lower() != review.settings():
        raise ValueError("Unexpected Instagram account")
    prepared = Prepared(ig, entry)
    wait_until(TARGET)
    if not TARGET <= now() < STOP or entry != checked_post():
        raise RuntimeError("Day 1 expired or changed")
    # Reuse the real-time review guard and push 'publishing' before media_publish.
    if not queue.publish_due(prepared, now=now()):
        raise RuntimeError("No valid approval at publication time")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "watch":
        if poll(HANDOFF):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                print("continue_launch=true", file=f)
    elif mode == "review":
        if decision() in ("skipped", "rejected", "expired", "published"):
            sys.exit(0)
        if now() < HANDOFF:
            raise RuntimeError("Too early for delivery")
        if poll(TARGET) and decision() == "approved":
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                print("approved=true", file=f)
        else:
            print("No approval. Nothing to publish.")
    elif mode == "notify":
        bot = Bot(os.environ["TELEGRAM_BOT_TOKEN"])
        receipt = review.Review(bot, now())
        if any(e["id"] == POST and e["status"] == "pending" for e in queue.load()):
            receipt.tell("Day 1 delivery stopped before publication. Check the Day 1 Instagram release in GitHub Actions.")
        else:
            receipt.notify()
            review.save_state(bot.token, receipt.data)
    elif mode == "deliver" and os.getenv("BS_CHECKPOINT") == "git":
        deliver()
    else:
        raise ValueError("Invalid launch mode or missing git checkpoints")
