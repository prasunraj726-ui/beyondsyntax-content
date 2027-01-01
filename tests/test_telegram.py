import os
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from agent import day_one
from agent.daily_review import Review, IST, state_path, read_state, may_publish
from agent.instagram import queue
from agent.telegram_bot import Bot, TelegramError


class Fake:
    token="000:fake-secret"
    def __init__(self):
        self.sent=[]
        self.media=[]
        self.inbox=[]
        self.acks=[]

    def message(self,user,text,**kwargs):
        self.sent.append((user,text,kwargs))
        return {"message_id":len(self.sent)}

    def album(self,user,paths):
        self.media.append((user,[p.read_bytes() for p in paths]))

    def updates(self,offset):
        return [u for u in self.inbox if u["update_id"]>=offset]

    def acknowledge(self,id):
        self.acks.append(id)

    def press(self,action,s,user=87654321,chat=None,msg=None):
        self.inbox.append(dict(update_id=len(self.inbox)+1,callback_query={
            "id":"callback","data":s["nonce"]+":"+action,"from":{"id":user},
            "message":{"chat":{"type":"private","id":chat or user},
                       "message_id":msg or s["messages"]["87654321"]}}))

    def edit(self,text):
        self.inbox.append(dict(update_id=len(self.inbox)+1,message={
            "from":{"id":87654321},"chat":{"type":"private","id":87654321},
            "text":text,"message_id":99}))


class DailyTests(TestCase):
    def setUp(self):
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.bot=Fake()
        for ctx in (patch.multiple(queue, ROOT=self.root, QUEUE=self.root/"data/queue.json",
                                   PUBLISH_DIR=self.root/"publish"),
                    patch.dict(os.environ, TELEGRAM_BOT_TOKEN=self.bot.token,
                               TELEGRAM_REVIEWER_IDS="87654321", BS_INSTAGRAM_HANDLE="@test",
                               BS_TELEGRAM_ENABLED="true", BS_LIVE="true", BS_CHECKPOINT="",
                               BS_IMAGE_BASE_URL="https://example.org")):
            ctx.start()
            self.addCleanup(ctx.stop)

    def at(self,h,m=0,d=1):
        return datetime(2027,1,d,h,m,tzinfo=IST)

    def tick(self,h=9,m=5,d=1,trial=False):
        r=Review(self.bot,self.at(h,m,d),trial)
        r.run()
        return r.s

    def approve_launch(self):
        self.bot.press("approve", self.tick())
        self.tick(16)

    def test_launch_watcher(self):
        self.bot.press("approve", self.tick())
        with patch.object(day_one, "Bot", return_value=self.bot), patch.object(day_one, "now", return_value=self.at(16)), \
                patch.object(day_one.subprocess, "run") as save, patch.object(day_one.time, "sleep", side_effect=AssertionError):
            self.assertTrue(day_one.poll(day_one.HANDOFF))
            self.assertEqual(save.call_count, 2)
            self.assertEqual(day_one.decision(), "approved")
            self.assertEqual(day_one.checked_post()["id"], "001-dsa150:daily")
            self.assertTrue(day_one.poll(day_one.TARGET))
            self.assertEqual(save.call_count, 2)

    def test_launch_only_after_7_and_once(self):
        self.approve_launch()
        with patch.object(day_one, "Instagram") as client, patch.object(day_one, "now") as clock, \
                patch.object(day_one, "wait_until") as wait:
            clock.return_value = self.at(18, 51)
            ig = client.return_value
            ig.me.return_value = {"username":"test"}
            ig.prepare_carousel.return_value = "prepared"
            def advance(at):
                self.assertEqual(at, self.at(19))
                ig.prepare_carousel.assert_called_once()
                ig.publish_prepared.assert_not_called()
                clock.return_value = at
            def publish(parent):
                self.assertEqual(clock(), self.at(19))
                self.assertEqual(queue.load()[0]["status"], "publishing")
                return {"media_id":"123"}
            wait.side_effect = advance
            ig.publish_prepared.side_effect = publish
            day_one.deliver()
            self.assertEqual(queue.load()[0]["status"], "published")
            with self.assertRaises(RuntimeError):
                day_one.deliver()
            ig.publish_prepared.assert_called_once_with("prepared")

    def test_launch_blocks_invalid_inputs(self):
        self.approve_launch()
        with patch.object(day_one, "Instagram") as client, patch.object(day_one, "now") as clock:
            for at in (self.at(18, 47), self.at(19, 5), self.at(19, d=2)):
                clock.return_value = at
                with self.assertRaises(RuntimeError):
                    day_one.deliver()
            clock.return_value = self.at(18, 55)
            with patch.dict(os.environ, TELEGRAM_REVIEWER_IDS="12"):
                with self.assertRaises(RuntimeError):
                    day_one.deliver()
            client.assert_not_called()
            client.return_value.me.return_value = {"username":"wrong"}
            with self.assertRaises(ValueError):
                day_one.deliver()
            entry = queue.load()[0]
            queue.save([dict(entry, caption="changed")])
            with self.assertRaises(ValueError):
                day_one.deliver()
            queue.save([entry, dict(entry, id="other")])
            with self.assertRaises(RuntimeError):
                day_one.deliver()
            client.return_value.prepare_carousel.assert_not_called()

    def test_launch_rechecks_before_sending(self):
        self.approve_launch()
        with patch.object(day_one, "Instagram") as client, patch.object(day_one, "now") as clock, \
                patch.object(day_one, "wait_until") as wait:
            clock.return_value = self.at(18, 55)
            client.return_value.me.return_value = {"username":"test"}
            with self.assertRaises(RuntimeError):
                day_one.deliver()  # simulated premature wakeup
            def revoke(at):
                clock.return_value = at
                os.environ["BS_TELEGRAM_ENABLED"] = "false"
            wait.side_effect = revoke
            with self.assertRaises(RuntimeError):
                day_one.deliver()
            client.return_value.publish_prepared.assert_not_called()
            self.assertEqual(queue.load()[0]["status"], "pending")

    def test_end_to_end(self):
        self.tick(9,0)
        self.assertFalse(self.bot.media)
        s=self.tick()
        self.assertEqual(len(self.bot.media[0][1]),5)
        buttons=self.bot.sent[-1][2]["reply_markup"]["inline_keyboard"]
        self.assertEqual(sum(map(len,buttons)),5)
        self.assertTrue(all(len(b["callback_data"].encode())<=64 for row in buttons for b in row))
        self.bot.press("approve",s)
        self.tick(10)
        self.assertEqual(len(queue.load()),1)
        entry=queue.load()[0]
        self.assertEqual([ (self.root/f).read_bytes() for f in entry["images"] ],self.bot.media[0][1])
        self.assertEqual(entry["caption"],self.bot.sent[0][1])
        self.assertFalse(queue.has_due(self.at(18,59)))
        self.assertTrue(queue.has_due(self.at(19)))
        self.assertFalse(queue.has_due(self.at(19,d=2)))
        self.assertFalse(may_publish(dict(entry,digest="changed"),self.at(19)))
        self.assertFalse(may_publish(dict(entry,scheduled_at="changed"),self.at(19)))
        with patch.dict(os.environ,TELEGRAM_REVIEWER_IDS="22"):
            self.assertFalse(queue.has_due(self.at(19)))
        with patch.dict(os.environ,BS_TELEGRAM_ENABLED="false"):
            self.assertFalse(queue.has_due(self.at(19)))
        ig=Mock()
        ig.me.return_value={"username":"test"}
        ig.publish_carousel.return_value=dict(media_id="12",permalink="https://example.org/p/12")
        queue.publish_due(ig,self.at(19))
        self.tick(19,5)
        self.tick(19,10)
        self.assertEqual(sum("/p/12" in t for _,t,_ in self.bot.sent),1)
        self.assertFalse(queue.publish_due(ig,self.at(19,20)))
        ig.publish_carousel.assert_called_once()
        for p in [state_path(),queue.QUEUE]:
            self.assertNotIn(b"87654321",p.read_bytes())
            self.assertNotIn(self.bot.token.encode(),p.read_bytes())

    def test_reminders_and_expiry(self):
        s=self.tick()
        for h in (13,14,14,17,18,18):
            self.tick(h)
        self.assertEqual(sum("still needs" in t for _,t,_ in self.bot.sent),2)
        self.bot.press("approve",s)
        self.assertEqual(self.tick(19)["status"],"expired")
        self.assertEqual(self.tick(9,5,2)["status"],"pending")
        self.assertFalse(queue.load())

    def test_unauthorized_and_stale(self):
        s=self.tick()
        self.bot.press("approve",s,user=22)
        self.bot.press("approve",s,chat=22)
        self.bot.press("approve",s,msg=12345)
        self.bot.press("again",s)
        self.bot.press("approve",s)
        new=self.tick(10)
        self.assertEqual(new["status"],"pending")
        self.assertNotEqual(new["fingerprint"],s["fingerprint"])
        self.assertEqual(self.bot.acks,["callback"])
        self.assertFalse(queue.load())

    def test_edit(self):
        s=self.tick()
        self.bot.press("edit",s)
        self.assertEqual(self.tick(10)["status"],"editing")
        self.bot.edit("/title "+"a"*100)
        self.assertEqual(self.tick(11)["status"],"editing")
        self.bot.edit("/title The photo queue")
        self.bot.press("approve",s)
        new=self.tick(12)
        self.assertEqual(new["status"],"pending")
        self.assertNotIn(b"The photo queue",state_path().read_bytes())
        self.assertFalse(queue.load())
        self.bot.press("approve",new)
        self.tick(13)
        self.assertIn("The photo queue",queue.load()[0]["caption"])

    def test_skip_and_reject(self):
        for day,act,status in [(1,"skip","skipped"),(2,"reject","rejected")]:
            s=self.tick(d=day)
            self.bot.press(act,s)
            self.bot.press("approve",s)
            self.assertEqual(self.tick(10,d=day)["status"],status)
            self.assertEqual(self.tick(19,d=day)["status"],status)
        self.assertFalse(queue.load())

    def test_changed_content(self):
        s=self.tick()
        self.bot.press("approve",s)
        with patch.dict(os.environ,BS_INSTAGRAM_HANDLE="@new"):
            self.assertEqual(self.tick(11)["status"],"pending")
        self.assertFalse(queue.load())

    def test_rebrand_requires_new_preview_and_approval(self):
        old = self.tick()
        self.bot.press("approve", old)
        self.tick(10)
        former = queue.load()[0]
        with patch.dict(os.environ, BS_INSTAGRAM_HANDLE="@beyondsyntaxandaibyrini"):
            self.assertFalse(may_publish(former, self.at(19)))
            fresh = self.tick(16)
            self.assertEqual(fresh["handle"], "cogni_syntax")
            self.assertEqual(fresh["status"], "pending")
            self.assertNotEqual(old["nonce"], fresh["nonce"])
            self.assertEqual(queue.load()[0]["status"], "superseded")
            self.assertFalse(queue.has_due(self.at(19)))
            self.assertIn("#Cognisyntax", self.bot.sent[-2][1])
            self.bot.press("approve", old)
            self.assertEqual(self.tick(16, 1)["status"], "pending")
            self.bot.press("approve", fresh)
            self.assertEqual(self.tick(16, 2)["status"], "approved")
            self.assertEqual(len(queue.load()), 1)
            self.assertTrue(queue.has_due(self.at(19)))
            self.assertFalse(may_publish(former, self.at(19)))
            self.assertEqual(day_one.checked_post()["review"], fresh["nonce"])

    def test_retired_account_cannot_receive_cognisyntax_post(self):
        with patch.dict(os.environ, BS_INSTAGRAM_HANDLE="@beyondsyntaxandaibyrini"):
            self.approve_launch()
            approved = day_one.checked_post()
            with patch.object(day_one, "now", return_value=self.at(19)), patch.object(day_one, "Instagram") as client:
                ig = client.return_value
                ig.me.return_value = {"username": "beyondsyntaxandaibyrini"}
                with self.assertRaisesRegex(ValueError, "Unexpected Instagram account"):
                    day_one.deliver()
                ig.prepare_carousel.assert_not_called()
                ig.publish_prepared.assert_not_called()
                os.environ["BS_INSTAGRAM_HANDLE"] = "@cogni_syntax"
                self.assertEqual(day_one.checked_post(), approved)
                ig.me.return_value = {"username": "cogni_syntax"}
                ig.prepare_carousel.return_value = "prepared"
                ig.publish_prepared.return_value = {"media_id": "fake"}
                day_one.deliver()
                ig.publish_prepared.assert_called_once_with("prepared")

    def test_rebrand_preserves_uncertain_delivery(self):
        self.approve_launch()
        queue.save([dict(queue.load()[0], status="uncertain")])
        with patch.dict(os.environ, BS_INSTAGRAM_HANDLE="@cogni_syntax"):
            with self.assertRaises(RuntimeError):
                self.tick(17)
        self.assertEqual(queue.load()[0]["status"], "uncertain")

    def test_trial(self):
        s=self.tick(trial=True)
        self.bot.press("approve",s)
        self.assertEqual(self.tick(10,trial=True)["status"],"approved")
        self.assertFalse(queue.load())
        self.assertNotIn("daily",read_state(self.bot.token))

    def test_legacy_batch_cannot_publish(self):
        entry=dict(id="001-dsa150:daily",episode="001-dsa150",status="pending",
                   scheduled_at=self.at(19).isoformat(),approved_by="GitHub")
        queue.save([entry])
        self.assertFalse(queue.has_due(self.at(19)))
        ig=Mock()
        self.assertFalse(queue.publish_due(ig,self.at(19)))
        ig.me.assert_not_called()

    def test_transport(self):
        bot=Bot(self.bot.token)
        with patch("agent.telegram_bot.urlopen") as send:
            send.return_value.__enter__.return_value.read.return_value=b'{"ok":true,"result":[]}'
            file=self.root/"slide.jpg"
            file.write_bytes(b"slide-payload")
            bot.album(87654321,[file]*5)
            request=send.call_args.args[0]
            self.assertEqual(request.data.count(b"slide-payload"),5)
            self.assertEqual(request.data.count(b"attach://"),5)
            send.side_effect=OSError(request.full_url)
            with self.assertRaises(TelegramError) as e:
                bot.updates(0)
            self.assertNotIn(bot.token,str(e.exception))


    def test_private_pairing(self):
        from telegram_trial import pair
        self.bot.edit("/start 123")
        self.assertIsNone(pair(self.bot,"wrong"))
        self.assertEqual(pair(self.bot,"123"),87654321)
        self.bot.inbox[0]["message"]["chat"]["type"]="group"
        self.assertIsNone(pair(self.bot,"123"))

    def test_local_rehearsal(self):
        from telegram_trial import main
        fake=self.bot
        fake.call=lambda method: {"username":"test_bot"} if method=="getMe" else {}
        def reply(_):
            from agent.daily_review import read_state
            s=read_state(fake.token)["trial"]
            fake.press("approve",s)
        with patch.dict(os.environ,BS_TELEGRAM_ENABLED="false"), patch("telegram_trial.getpass",return_value=fake.token), \
                patch("telegram_trial.Bot",return_value=fake), patch("telegram_trial.pair",return_value=87654321), \
                patch("telegram_trial.time.sleep",side_effect=reply), patch("builtins.print") as log:
            main()
            self.assertIn("approved", str(log.call_args))
            self.assertNotIn(fake.token, str(log.call_args_list))
        self.assertFalse(queue.load())
