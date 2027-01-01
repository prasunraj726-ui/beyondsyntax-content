"""Publish carousels with the Instagram API (Instagram or Meta Unified Login).

Flow (per Meta's Content Publishing docs):
  1. one image container per slide   POST /{ig_id}/media  image_url, is_carousel_item=true
  2. wait until each is FINISHED      GET  /{container}?fields=status_code
  3. carousel container               POST /{ig_id}/media  media_type=CAROUSEL, children, caption
  4. publish                          POST /{ig_id}/media_publish  creation_id
Images must be public JPEG URLs (Instagram downloads them itself).
Uses only the standard library so the GitHub Action stays fast.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

HOST = "https://graph.instagram.com"
UNIFIED = "https://graph.facebook.com"
VERSION = os.getenv("BS_IG_API_VERSION", "v26.0")


class InstagramError(RuntimeError):
    pass


def _http(method: str, url: str, params: dict) -> dict:
    """Default transport. Tests swap this out."""
    headers = {}
    if url.startswith(UNIFIED + "/"):
        # Keep the system user token out of query strings and bodies.
        headers["Authorization"] = "Bearer " + params["access_token"]
        params = {k: v for k, v in params.items() if k != "access_token"}
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}", headers=headers, method="GET")
    else:
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            err = json.loads(body).get("error", {})
            code = int(err["code"])
            subcode = int(err.get("error_subcode") or 0)
        except (ValueError, KeyError, AttributeError, TypeError):
            code = subcode = 0
        raise InstagramError(f"HTTP {e.code} (code {code}, subcode {subcode})") from None


class Instagram:
    def __init__(self, token: str | None = None, transport=_http, sleep=time.sleep, login=None):
        self.login = login or os.getenv("BS_IG_LOGIN", "instagram")
        if self.login not in ("instagram", "unified"):
            raise InstagramError("Unknown Instagram login method")
        self.host = UNIFIED if self.login == "unified" else HOST
        self.token = (token or os.getenv("IG_ACCESS_TOKEN", "")).strip()
        if not self.token:
            raise InstagramError("IG_ACCESS_TOKEN is not set. See INSTAGRAM_SETUP.md.")
        self.http, self.sleep = transport, sleep
        self._user = None

    def _call(self, method, path, **params):
        params["access_token"] = self.token
        return self.http(method, f"{self.host}/{VERSION}/{path}", params)

    # ---------------------------------------------------------------- account
    def me(self) -> dict:
        if self._user is not None:
            return self._user
        if self.login == "unified":
            # /me identifies the integration, never the destination account.
            from ..config import configured_handle
            expected = configured_handle().lstrip("@").lower()
            if not expected:
                raise InstagramError("Missing Instagram account setting")
            accounts = self._call("GET", "me/assigned_instagram_accounts", fields="id,username")
            matches = [a for a in accounts.get("data", [])
                       if a.get("username", "").lower() == expected]
            if len(matches) != 1 or not str(matches[0].get("id", "")).isdigit():
                raise InstagramError("Expected exactly one matching Instagram account")
            self._user = dict(username=matches[0]["username"], user_id=str(matches[0]["id"]))
        else:
            self._user = self._call("GET", "me", fields="user_id,username,account_type")
        return self._user

    def can_publish(self) -> bool:
        required = "instagram_content_publish" if self.login == "unified" else "instagram_business_content_publish"
        permissions = self._call("GET", "me/permissions")
        return any(p.get("permission") == required and p.get("status") == "granted"
                   for p in permissions.get("data", []))

    def publishing_limit(self) -> dict:
        r = self._call("GET", f"{self.me()['user_id']}/content_publishing_limit",
                       fields="quota_usage,config")
        return (r.get("data") or [{}])[0]

    def refresh_token(self) -> dict:
        """Long-lived tokens last 60 days; refresh any time after they're 24h old."""
        if self.login == "unified":
            raise InstagramError("Manage Unified Login credentials through Meta")
        return self.http("GET", f"{HOST}/refresh_access_token",
                         {"grant_type": "ig_refresh_token", "access_token": self.token})

    # ------------------------------------------------------------- publishing
    def _wait(self, container_id: str, timeout_s: int = 300):
        waited = 0
        while True:
            st = self._call("GET", container_id, fields="status_code,status")
            code = st.get("status_code")
            if code in ("FINISHED", "PUBLISHED"):
                return
            if code in ("ERROR", "EXPIRED"):
                raise InstagramError(f"Container {container_id} {code}: {st.get('status')}")
            if waited >= timeout_s:
                raise InstagramError(f"Container {container_id} still {code} after {timeout_s}s")
            self.sleep(5)
            waited += 5

    def publish_carousel(self, image_urls: list[str], caption: str, alt_texts: list[str] | None = None,
                         log=print) -> dict:
        parent = self.prepare_carousel(image_urls, caption, alt_texts, log)
        return self.publish_prepared(parent)

    def prepare_carousel(self, image_urls: list[str], caption: str,
                         alt_texts: list[str] | None = None, log=print) -> str:
        if not 2 <= len(image_urls) <= 10:
            raise InstagramError(f"A carousel needs 2-10 images, got {len(image_urls)}.")
        if len(caption) > 2200:
            raise InstagramError(f"Caption is {len(caption)} characters; the limit is 2,200.")
        ig_id = self.me()["user_id"]
        children = []
        for i, url in enumerate(image_urls):
            params = {"image_url": url, "is_carousel_item": "true"}
            if alt_texts and i < len(alt_texts) and alt_texts[i]:
                params["alt_text"] = alt_texts[i][:1000]
            cid = self._call("POST", f"{ig_id}/media", **params)["id"]
            children.append(cid)
            log(f"    slide {i + 1}/{len(image_urls)} uploaded")
        for cid in children:
            self._wait(cid)
        parent = self._call("POST", f"{ig_id}/media", media_type="CAROUSEL",
                            children=",".join(children), caption=caption)["id"]
        self._wait(parent)
        return parent

    def publish_prepared(self, parent: str) -> dict:
        ig_id = self.me()["user_id"]
        media_id = self._call("POST", f"{ig_id}/media_publish", creation_id=parent)["id"]
        # The post is live now. Nothing after this line may raise, or a retry would post it twice.
        try:
            link = self._call("GET", media_id, fields="permalink").get("permalink", "")
        except Exception:
            link = ""
        return {"media_id": media_id, "permalink": link}
