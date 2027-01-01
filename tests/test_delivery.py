import os
import shutil
import tempfile
import unittest
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
from types import SimpleNamespace
from agent.instagram import queue as q
from agent.instagram.publisher import Instagram
from run import cmd_dsa_approve


class Delivery(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.folder=self.root/"001-two-snacks"
        shutil.copytree(q.ROOT/"review"/self.folder.name,self.folder)
        for ctx in (patch.multiple(q, ROOT=self.root,PUBLISH_DIR=self.root/"publish",QUEUE=self.root/"data"/"queue.json"),
                    patch.dict(os.environ, BS_INSTAGRAM_HANDLE="@test", BS_LIVE="true", BS_CHECKPOINT="", BS_IMAGE_BASE_URL="https://example.org")):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.start=datetime(2027,1,1,19,tzinfo=q.TZ)
        self.times=[self.start+timedelta(hours=h) for h in (0,48,49)]
        self.sent=[]
        self.ig=Instagram("fake",login="instagram",transport=self.transport,sleep=lambda _:None)

    def transport(self,method,url,params):
        self.sent.append((url,params))
        if url.endswith("/me"): return dict(username="test",user_id="1")
        if url.endswith("/media_publish"):
            self.assertIn("publishing",[e["status"] for e in q.load()])
            return dict(id="123")
        if url.endswith("/media"): return dict(id=str(len(self.sent)))
        return dict(status_code="FINISHED")

    def approve(self):
        cmd_dsa_approve(SimpleNamespace(folder=self.folder,by="QA"))

    def prepare(self):
        self.approve()
        q.schedule(self.folder,self.times)

    def test_unapproved(self):
        import json
        path=self.folder/"package.json"
        data=json.loads(path.read_bytes())
        data["status"]="awaiting_approval"
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError): q.schedule(self.folder,self.times)

    def test_caption_change(self):
        self.approve()
        p=self.folder/"posts.json"
        p.write_text(p.read_text(encoding="utf8").replace("₹100","₹200"),encoding="utf8")
        with self.assertRaises(ValueError): q.schedule(self.folder,self.times)

    def test_bad_times(self):
        self.approve()
        with self.assertRaises(ValueError): q.schedule(self.folder,self.times[::-1])

    def test_dry_run(self):
        self.prepare()
        before=q.load()
        self.assertEqual(len(q.publish_due(None,self.times[-1],dry_run=True)),3)
        self.assertEqual(before,q.load())
        self.assertFalse(self.sent)

    def test_scheduled_posts(self):
        self.prepare()
        self.assertFalse(q.has_due(self.start-timedelta(seconds=1)))
        for time in self.times:
            self.assertEqual(len(q.publish_due(self.ig,time)),1)
            self.assertFalse(q.publish_due(self.ig,time))
        self.assertEqual(sum("image_url" in params for _,params in self.sent),19)
        self.assertEqual(sum(url.endswith("/media_publish") for url,_ in self.sent),3)
        self.assertEqual(q.schedule(self.folder,self.times),[])

    def test_uncertain(self):
        self.prepare()
        self.ig.publish_carousel=lambda *a,**k: (_ for _ in ()).throw(TimeoutError())
        with self.assertRaises(RuntimeError): q.publish_due(self.ig,self.start)
        self.assertEqual(q.load()[0]["status"],"uncertain")
        with self.assertRaises(RuntimeError): q.has_due(self.times[-1])
        with self.assertRaises(ValueError): q.schedule(self.folder,self.times)

    def test_disabled(self):
        self.prepare()
        os.environ["BS_LIVE"]="false"
        with self.assertRaises(RuntimeError): q.publish_due(self.ig,self.start)
        self.assertFalse(self.sent)

    def test_account(self):
        self.prepare()
        os.environ["BS_INSTAGRAM_HANDLE"]="wrong"
        with self.assertRaises(ValueError): q.publish_due(self.ig,self.start)
        self.assertEqual(q.load()[0]["status"],"pending")

    def test_modified_slide(self):
        self.prepare()
        with (self.root/q.load()[0]["images"][0]).open("ab") as f: f.write(b"x")
        with self.assertRaises(ValueError): q.publish_due(self.ig,self.start)
        self.assertFalse(self.sent)
