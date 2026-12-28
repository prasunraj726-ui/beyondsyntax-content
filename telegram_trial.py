"""Interactive rehearsal. The code never opens Instagram or stores the token."""
from datetime import datetime
from getpass import getpass
import os
import secrets
import tempfile
import time
from pathlib import Path

from agent.config import BRAND
from agent.daily_review import Review, IST, private_sender
from agent.instagram import queue
from agent.telegram_bot import Bot


def pair(bot, pin):
    for update in bot.updates(0):
        msg=update.get("message",{})
        user=private_sender(msg,msg.get("from",{}))
        if user and msg.get("text","").strip()=="/start "+pin:
            return user
    return None


def main():
    if os.getenv("BS_TELEGRAM_ENABLED")=="true":
        raise SystemExit("Stop the online bot first. Only one client can read the bot inbox.")
    os.environ.setdefault("BS_INSTAGRAM_HANDLE",BRAND["handle"])
    os.environ["BS_LIVE"]="false"
    os.environ["BS_CHECKPOINT"]=""
    print("Use a new dedicated Telegram bot. Keep its token private.")
    bot=Bot(getpass("Paste your BotFather token (hidden) and press Enter: ").strip())
    name=bot.call("getMe")["username"]
    if bot.call("getWebhookInfo").get("url"):
        raise SystemExit("This bot already uses a webhook. Choose a separate bot.")
    pin=secrets.token_hex(5)
    print(f"Send this exact message privately to @{name} in Telegram\n/start {pin}")
    for _ in range(100):
        user=pair(bot,pin)
        if user:
            break
        time.sleep(3)
    else:
        raise SystemExit("No matching message. Run the trial again.")
    os.environ["TELEGRAM_REVIEWER_IDS"]=str(user)
    print(f"Your TELEGRAM_REVIEWER_IDS value is {user}. Keep it private.")
    print("Use the Telegram buttons now. Try Request changes, then approve the revised draft.")
    with tempfile.TemporaryDirectory() as tmp:
        queue.ROOT=Path(tmp)
        queue.QUEUE=queue.ROOT/"queue.json"
        for _ in range(200):
            review=Review(bot,datetime.now(IST),trial=True)
            review.run()
            if review.s["status"] in ("approved","skipped","rejected"):
                print("Trial result:",review.s["status"],"• no Instagram post was queued.")
                return
            time.sleep(3)
    print("Trial ended without a decision.")


if __name__=="__main__":
    main()
