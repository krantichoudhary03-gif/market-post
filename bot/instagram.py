"""Publish photos with the official Instagram API.

Works with both token types: Unified login (graph.facebook.com, never expires)
and the older Instagram login (graph.instagram.com).
"""
import os
import sys
import time

import requests

HOSTS = ("https://graph.facebook.com/v25.0", "https://graph.instagram.com/v25.0")
_api = [HOSTS[0]]


class InstagramError(RuntimeError):
	pass


def _call(method, path, token, **params):
	payload = {**params, "access_token": token}
	if method == "POST":  # send in the body so long captions are safe
		r = requests.request(method, f"{_api[0]}/{path}", data=payload, timeout=60)
	else:
		r = requests.request(method, f"{_api[0]}/{path}", params=payload, timeout=60)
	try:
		body = r.json()
	except ValueError:
		body = {"raw": r.text[:300]}
	if r.status_code >= 400 or "error" in body:
		err = body.get("error", body)
		raise InstagramError(f"Instagram API error on {path}: {err.get('message', err) if isinstance(err, dict) else err}")
	return body


def _find_account(token, host, ig_id):
	if ig_id:
		return ig_id, _call("GET", ig_id, token, fields="username").get("username", "?")
	if "instagram" in host:
		me = _call("GET", "me", token, fields="user_id,username")
		return me.get("user_id") or me["id"], me.get("username", "?")
	dbg = _call("GET", "debug_token", token, input_token=token).get("data", {})
	for sc in dbg.get("granular_scopes", []):
		if sc.get("scope") == "instagram_content_publish" and sc.get("target_ids"):
			found = sc["target_ids"][0]
			return found, _call("GET", found, token, fields="username").get("username", "?")
	raise InstagramError("no Instagram account found for this token")


def account(token, ig_id=None):
	"""Find which API host the token works on, and the Instagram account it posts to."""
	ig_id = ig_id or os.environ.get("IG_USER_ID", "").strip() or None
	errors = []
	for host in HOSTS:
		_api[0] = host
		try:
			return _find_account(token, host, ig_id)
		except InstagramError as e:
			errors.append(f"{host.split('/')[2]}: {e}")
	raise InstagramError("The Instagram token did not work. " + " | ".join(errors))


def _wait_ready(container_id, token, label, tries=30):
	for _ in range(tries):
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


def _publish(token, ig_id, container_id):
	media_id = _call("POST", f"{ig_id}/media_publish", token, creation_id=container_id)["id"]
	return media_id, _call("GET", media_id, token, fields="permalink").get("permalink", "")


def post_carousel(token, image_urls, caption, ig_id):
	"""One post, up to 10 swipeable photos."""
	kids = []
	for u in image_urls[:10]:
		kids.append(_call("POST", f"{ig_id}/media", token, image_url=u, is_carousel_item="true")["id"])
	for k in kids:
		_wait_ready(k, token, "Carousel photo")
	c = _call("POST", f"{ig_id}/media", token, media_type="CAROUSEL", children=",".join(kids), caption=caption)
	_wait_ready(c["id"], token, "Carousel")
	return _publish(token, ig_id, c["id"])


def post_reel(token, video_url, caption, ig_id, local_file=None):
	"""Reel from a public video URL; if Instagram cannot fetch it, upload the file directly."""
	try:
		c = _call("POST", f"{ig_id}/media", token, media_type="REELS", video_url=video_url, caption=caption,
				  share_to_feed="true")
		_wait_ready(c["id"], token, "Reel", tries=60)
	except InstagramError:
		if not local_file:
			raise
		data = open(local_file, "rb").read()
		c = _call("POST", f"{ig_id}/media", token, media_type="REELS", upload_type="resumable", caption=caption,
				  share_to_feed="true")
		uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v25.0/{c['id']}"
		r = requests.post(uri, data=data, timeout=300,
						  headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))})
		if r.status_code >= 400:
			raise InstagramError(f"Reel upload failed: {r.text[:200]}")
		_wait_ready(c["id"], token, "Reel", tries=60)
	return _publish(token, ig_id, c["id"])


def post_story(token, image_url, ig_id):
	c = _call("POST", f"{ig_id}/media", token, media_type="STORIES", image_url=image_url)
	_wait_ready(c["id"], token, "Story")
	return _publish(token, ig_id, c["id"])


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
