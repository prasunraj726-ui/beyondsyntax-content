"""Exercise the production Unified Login path with a fake Graph transport."""
import os
from unittest import TestCase
from unittest.mock import patch

from agent.instagram.publisher import Instagram, InstagramError, _http


class Unified(TestCase):
    def setUp(self):
        ctx = patch.dict(os.environ, BS_IG_LOGIN="unified", BS_INSTAGRAM_HANDLE="@cogni_syntax")
        ctx.start()
        self.addCleanup(ctx.stop)
        self.accounts = [dict(id="11", username="other"), dict(id="22", username="cogni_syntax")]
        self.calls = []
        self.grant = "granted"
        self.ig = Instagram("fake", transport=self.graph)

    def graph(self, method, url, params):
        self.assertTrue(url.startswith("https://graph.facebook.com/"))
        path = url.split("/", 4)[-1]
        self.calls.append((method, path))
        if path == "me/assigned_instagram_accounts":
            return {"data": self.accounts}
        if path == "me/permissions":
            return {"data": [{"permission": "instagram_content_publish", "status": self.grant}]}
        if path == "22/content_publishing_limit":
            return {"data": [{"quota_usage": 0, "config": {"quota_total": 100}}]}
        if path == "22/media":
            return {"id": str(len(self.calls))}
        if path == "22/media_publish":
            return {"id": "101"}
        if path == "101":
            return {"permalink": "https://example.org/post"}
        if path.isdigit():
            return {"status_code": "FINISHED"}
        raise AssertionError(path)

    def test_preflight_and_two_phase_carousel(self):
        self.assertEqual(self.ig.me()["user_id"], "22")
        self.assertTrue(self.ig.can_publish())
        self.assertEqual(self.ig.publishing_limit()["quota_usage"], 0)
        self.assertTrue(all(method == "GET" for method, _ in self.calls))
        parent = self.ig.prepare_carousel(["https://example.org/image"] * 5, "caption")
        self.assertEqual(self.calls.count(("POST", "22/media")), 6)
        self.assertNotIn(("POST", "22/media_publish"), self.calls)
        self.assertEqual(self.ig.publish_prepared(parent)["media_id"], "101")
        self.assertEqual(self.calls.count(("POST", "22/media_publish")), 1)

    def test_missing_and_ambiguous_account(self):
        for rows in ([], self.accounts[:1], self.accounts * 2):
            self.accounts = rows
            with self.assertRaises(InstagramError):
                self.ig.prepare_carousel(["a", "b"], "caption")
        self.assertTrue(all(method == "GET" for method, _ in self.calls))

    def test_missing_permission_and_no_legacy_refresh(self):
        self.grant = "declined"
        self.assertFalse(self.ig.can_publish())
        with self.assertRaises(InstagramError):
            self.ig.refresh_token()
        self.assertEqual(self.calls, [("GET", "me/permissions")])

    @patch("urllib.request.urlopen")
    def test_bearer_auth(self, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = b"{}"
        for verb in ("GET", "POST"):
            _http(verb, "https://graph.facebook.com/v26.0/22/media",
                  {"fields": "id", "access_token": "test-only"})
            req = urlopen.call_args.args[0]
            self.assertEqual(req.get_header("Authorization"), "Bearer test-only")
            self.assertNotIn("test-only", req.full_url)
            self.assertNotIn(b"test-only", req.data or b"")
