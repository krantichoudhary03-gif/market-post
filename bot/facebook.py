"""Facebook Page copy of every Instagram post (same photos, Reel, Story, captions).
Runs only when the saved token can see a Facebook Page; otherwise it skips quietly,
and a Facebook problem never stops the Instagram posts."""
import datetime as dt
import json
import os
import time

import requests

from .market_data import IST

API = "https://graph.facebook.com/v25.0"


class FacebookError(Exception):
	pass


def _call(method, path, token, **params):
	args = {**params, "access_token": token}
	r = (requests.get(f"{API}/{path}", params=args, timeout=60) if method == "GET"
		 else requests.post(f"{API}/{path}", data=args, timeout=120))
	body = r.json() if r.headers.get("content-type", "").startswith(("application/json", "text/javascript")) else {}
	if r.status_code != 200 or "error" in body:
		raise FacebookError((body.get("error") or {}).get("message") or r.text[:200])
	return body


def _safe(e):
	"""Network errors can contain the URL with the token in it - never print those."""
	return type(e).__name__ if isinstance(e, requests.RequestException) else str(e)


def page(token, ig_id, cfg):
	"""Returns (page_id, page_token, name) of the Page linked to the Instagram account, or None."""
	try:
		pages = _call("GET", "me/accounts", token, fields="id,name,access_token,instagram_business_account").get("data", [])
	except (FacebookError, requests.RequestException) as e:
		print(f"Facebook: no Page access ({_safe(e)})")
		return None
	want = str(cfg.get("facebook_page_id") or "").strip()
	pick = ([p for p in pages if want and p["id"] == want]
			or [p for p in pages if (p.get("instagram_business_account") or {}).get("id") == str(ig_id)]
			or (pages if len(pages) == 1 else []))
	if not pick or not pick[0].get("access_token"):
		print("Facebook: no Page found for this token - skipping Facebook")
		return None
	return pick[0]["id"], pick[0]["access_token"], pick[0]["name"]


def _photo(pid, ptok, url, **extra):
	return _call("POST", f"{pid}/photos", ptok, url=url, **extra)


def post_photos(pid, ptok, urls, caption):
	if len(urls) == 1:
		res = _photo(pid, ptok, urls[0], message=caption)
		return res.get("post_id") or res["id"]
	ids = [_photo(pid, ptok, u, published="false")["id"] for u in urls]
	res = _call("POST", f"{pid}/feed", ptok, message=caption,
				attached_media=json.dumps([{"media_fbid": i} for i in ids]))
	return res["id"]


def post_reel(pid, ptok, video_file, caption):
	start = _call("POST", f"{pid}/video_reels", ptok, upload_phase="start")
	vid = start["video_id"]
	blob = video_file.read_bytes()
	r = requests.post(f"https://rupload.facebook.com/video-upload/v25.0/{vid}", data=blob, timeout=300,
					  headers={"Authorization": f"OAuth {ptok}", "offset": "0", "file_size": str(len(blob))})
	if r.status_code != 200:
		raise FacebookError(f"Reel upload failed: {r.text[:200]}")
	_call("POST", f"{pid}/video_reels", ptok, upload_phase="finish", video_id=vid,
		  video_state="PUBLISHED", description=caption)
	for _ in range(30):  # wait until Facebook has processed it
		st = (_call("GET", vid, ptok, fields="status").get("status") or {})
		if st.get("video_status") == "ready" or (st.get("publishing_phase") or {}).get("status") == "complete":
			break
		if st.get("video_status") == "error":
			raise FacebookError("Facebook could not process the Reel")
		time.sleep(10)
	return f"reel/{vid}"


def post_story(pid, ptok, url):
	photo = _photo(pid, ptok, url, published="false")["id"]
	res = _call("POST", f"{pid}/photo_stories", ptok, photo_id=photo)
	return res.get("post_id") or photo


def share(jobs, folder, token, ig_id, cfg):
	"""jobs: list of (key, function(pid, ptok) -> post id). Skips keys already in published.json."""
	done_file = folder / "published.json"
	done = json.loads(done_file.read_text()) if done_file.exists() else {}
	todo = [(k, f) for k, f in jobs if f"fb_{k}" not in done]
	if not todo:
		return
	token = os.environ.get("FB_ACCESS_TOKEN", "").strip() or token  # separate Facebook token if saved
	found = page(token, ig_id, cfg)
	if not found:
		return
	pid, ptok, name = found
	print(f"Posting to Facebook Page: {name}", flush=True)
	for key, post in todo:
		try:
			post_id = post(pid, ptok)
		except (FacebookError, requests.RequestException, KeyError) as e:
			print(f"Facebook {key}: FAILED - {_safe(e)}", flush=True)
			continue
		link = f"https://www.facebook.com/{post_id}"
		done = json.loads(done_file.read_text()) if done_file.exists() else {}
		done[f"fb_{key}"] = {"post_id": post_id, "link": link,
							 "posted_at": dt.datetime.now(IST).isoformat(timespec="seconds")}
		done_file.write_text(json.dumps(done, indent=2), encoding="utf-8")
		print(f"Facebook {key}: posted {link}", flush=True)
		time.sleep(5)
