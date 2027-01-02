from datetime import datetime, timedelta
from unittest import TestCase

from agent.review_window import IST, finish_window


class BackupWindow(TestCase):
    def run_clock(self, hour, minute, status, change=None):
        self.now = datetime(2027, 1, 2, hour, minute, tzinfo=IST)
        self.status = status
        self.polls = []

        def sleep(seconds):
            self.now += timedelta(seconds=seconds)

        def poll():
            self.polls.append(self.now)
            if change:
                self.status = change

        finish_window(lambda: self.now, lambda: self.status, poll, sleep)

    def test_approved_waits_for_actual_cutoff(self):
        self.run_clock(18, 57, "approved")
        self.assertEqual(self.now.hour, 19)
        self.assertEqual(self.now.minute, 0)
        self.assertFalse(self.polls)

    def test_late_approval(self):
        self.run_clock(18, 59, "pending", "approved")
        self.assertEqual(len(self.polls), 1)
        self.assertEqual(self.polls[0].hour, 18)
        self.assertEqual(self.now.hour, 19)

    def test_unanswered_expires(self):
        self.run_clock(18, 58, "editing")
        self.assertEqual(self.polls[-1].hour, 19)
        self.assertEqual(len(self.polls), 12)

    def test_no_wait_outside_window_or_after_rejection(self):
        for h, m, status in ((9,5,"pending"), (18,56,"approved"), (19,0,"pending"),
                             (18,57,"skipped"), (18,59,"rejected"), (18,58,"published")):
            self.run_clock(h, m, status)
            self.assertEqual((self.now.hour, self.now.minute), (h,m))
            self.assertFalse(self.polls)
