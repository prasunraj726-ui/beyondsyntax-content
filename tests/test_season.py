import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from agent.dsa import season
from agent.instagram import queue
from agent.instagram.review import inspect_episode
from season_release import batch, guide


class SeasonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for ctx in (patch.multiple(queue, ROOT=self.root, QUEUE=self.root/"data/queue.json",
                                    PUBLISH_DIR=self.root/"publish"),
                    patch.dict(os.environ, BS_CHECKPOINT="", BS_IMAGE_BASE_URL="https://example.org")):
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_plan(self):
        rows=season.calendar()
        self.assertEqual(len(rows),150)
        self.assertEqual(len({r["unit"] for r in rows}),15)
        self.assertEqual(rows[0]["date"],"2027-01-01")
        self.assertEqual(rows[-1]["date"],"2027-05-30")
        self.assertEqual(rows[-1]["recall"],[149,143,129])
        for i,r in enumerate(rows,1):
            self.assertEqual(r["day"],i)
            self.assertEqual(len(season.deck(r)),5)
            self.assertNotIn(r["answer"],season.caption(r))
            self.assertLessEqual(len(season.caption(r)),2200)
            self.assertTrue(all(1<=j<i for j in r["recall"]))
        for n in [0,151]:
            with self.assertRaises(ValueError):
                season.lesson(n)

    def test_guide(self):
        path=self.root/"guide.html"
        guide(path)
        html=path.read_text(encoding="utf8")
        self.assertNotIn("__DATA__",html)
        self.assertIn(season.lesson(150)["title"],html)

    def test_batch(self):
        out=self.root/"review"
        with patch("season_release.datetime", wraps=datetime) as clock:
            clock.now.return_value=datetime(2026,12,29,tzinfo=queue.TZ)
            batch(1,2,out)
            self.assertEqual(queue.load(),[])
            folder=out/season.slug(1)
            with self.assertRaises(ValueError):
                inspect_episode(folder,approved=True)
            key=(out/"REVIEW.txt").read_text().split()[2]
            with self.assertRaises(ValueError):
                batch(1,2,out,"wrong","tester")
            self.assertEqual(queue.load(),[])
            batch(1,2,out,key,"tester")
            self.assertEqual(season.upcoming()["day"],3)
            self.assertEqual(len(queue.load()),2)
            self.assertEqual(len(queue.publish_due(None,datetime(2027,1,1,19,tzinfo=queue.TZ),True)),1)
            self.assertEqual(queue.load()[0]["status"],"pending")
            with self.assertRaises(ValueError):
                batch(1,2,out,key,"tester")
            with self.assertRaises(ValueError):
                batch(1,8,out)

    def test_caption_edit(self):
        d=season.render_day(150,self.root)
        p=d/"posts.json"
        posts=json.loads(p.read_bytes())
        posts["daily"]["caption"]+=" changed"
        p.write_text(json.dumps(posts))
        with self.assertRaises(ValueError):
            inspect_episode(d)
