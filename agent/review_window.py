"""Finish a backup run near 19:00 IST without changing the approval cutoff."""
from datetime import datetime, timedelta
import os
import subprocess
import sys
import time

from .daily_review import IST, read_state


def decision():
    return read_state(os.environ["TELEGRAM_BOT_TOKEN"]).get("daily", {}).get("status")


def poll():
    subprocess.run([sys.executable, "-m", "agent.daily_review", "daily"], check=True)
    subprocess.run(["bash", ".github/save-review.sh"], check=True)


def finish_window(clock, status, refresh, sleep):
    start = clock()
    cutoff = start.replace(hour=19, minute=0, second=0, microsecond=0)
    if not cutoff - timedelta(minutes=3) <= start < cutoff:
        return
    while (left := (cutoff - clock()).total_seconds()) > 0:
        state = status()
        if state == "approved":
            sleep(left)
        elif state in ("pending", "editing"):
            sleep(min(10, left))
            if clock() < cutoff:
                refresh()
        else:
            return
    if status() in ("pending", "editing"):
        refresh()  # The normal review handler closes unanswered drafts at 19:00.


if __name__ == "__main__":
    finish_window(lambda: datetime.now(IST), decision, poll, time.sleep)
