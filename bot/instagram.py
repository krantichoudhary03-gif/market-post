"""Publish photos with the official Instagram API (Instagram Login, graph.instagram.com)."""
import os
import sys
import time

import requests

API = "https://graph.instagram.com/v25.0"


class InstagramError(RuntimeError):
    pass


def _call(method, path, token, **params):
    payload = {**params, "access_token": token}
    if method == "POST":  # send in the body so long captions are safe
        r = requests.request(method, f"{API}/{path}", data=payload, timeout=60)
    else:
        r = requests.request(method, f"{API}/{path}", params=payload, timeout=60)
    try:
        body = r.json()
    except ValueError:
        body = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in body:
        err = body.get("error", body)
        raise InstagramError(f"Instagram API error on {path}: {err.get('message', err) if isinstance(err, dict) else err}")
    return body


def account(token):
    me = _call("GET", "me", token, fields="user_id,username")
    return me.get("user_id") or me["id"], me.get("username", "?")


def _wait_ready(container_id, token, label):
    for _ in range(30):
        status = _call("GET", container_id, token, fields="status_code").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise InstagramError(f"{label}: Instagram could not process the image (status {status}).")
        time.sleep(5)
    raise InstagramError(f"{label}: Instagram took too long to process the image.")


def post_image(token, image_url, caption, ig_id=None):
    """Publish one photo as its own post. Returns (media id, link)."""
    ig_id = ig_id or account(token)[0]
    c = _call("POST", f"{ig_id}/media", token, image_url=image_url, caption=caption)
    _wait_ready(c["id"], token, "Photo")
    media_id = _call("POST", f"{ig_id}/media_publish", token, creation_id=c["id"])["id"]
    link = _call("GET", media_id, token, fields="permalink").get("permalink", "")
    return media_id, link


def refresh(token):
    """Long-lived tokens last 60 days; refreshing gives a fresh 60 days."""
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": token}, timeout=30)
    body = r.json()
    if "access_token" not in body:
        raise InstagramError(f"Token refresh failed: {body.get('error', body)}")
    return body["access_token"], int(body.get("expires_in", 0)) // 86400


if __name__ == "__main__":
    # python -m bot.instagram refresh  -> prints a refreshed token (used by the workflow)
    # python -m bot.instagram check    -> shows which account the token belongs to
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not tok:
        sys.exit("IG_ACCESS_TOKEN is not set")
    if sys.argv[1:] == ["refresh"]:
        new, days = refresh(tok)
        print(f"Token refreshed, valid for {days} more days", file=sys.stderr)
        print(new)
    else:
        print("Token works for @%s (id %s)" % account(tok)[::-1])
