"""Daily bundle: one 5-photo carousel, one Reel and one Story (post_style: carousel in config.yaml)."""
import datetime as dt
import json
import time

import requests

from . import captions, facebook, instagram, reel
from .market_data import IST


def prepare(cfg, data, folder):
	(folder / "carousel.txt").write_text(captions.carousel(cfg, data), encoding="utf-8")
	(folder / "reel.txt").write_text(captions.reel(cfg, data), encoding="utf-8")
	try:
		reel.make(cfg, data, folder)
		print("Reel and Story picture ready")
	except Exception as e:  # the carousel still goes out without them
		print(f"Could not make the Reel/Story: {e}")


def public(url):
	for _ in range(6):  # Instagram must be able to download the file
		if requests.head(url, timeout=20).status_code == 200:
			return True
		time.sleep(10)
	return False


def daily(folder, base, token, ig_id, cfg=None):
	"""Posts whatever is not posted yet; saves published.json after each one."""
	done_file = folder / "published.json"
	done = json.loads(done_file.read_text()) if done_file.exists() else {}
	photos = sorted(folder.glob("[0-9]_*.jpg"))
	jobs = [
		("carousel", lambda: instagram.post_carousel(
			token, [f"{base}/{p.name}" for p in photos], (folder / "carousel.txt").read_text(encoding="utf-8"), ig_id),
		 [f"{base}/{p.name}" for p in photos]),
		("reel", lambda: instagram.post_reel(
			token, f"{base}/reel.mp4", (folder / "reel.txt").read_text(encoding="utf-8"), ig_id, folder / "reel.mp4"),
		 [f"{base}/reel.mp4"]),
		("story", lambda: instagram.post_story(token, f"{base}/story.jpg", ig_id), [f"{base}/story.jpg"]),
	]
	failed = []
	for key, post, files in jobs:
		if key in done:
			print(f"{key}: already posted, skipping")
			continue
		if key != "carousel" and not (folder / files[0].rsplit("/", 1)[1]).exists():
			print(f"{key}: file not made today, skipping")
			continue
		if not all(public(u) for u in files):
			failed.append(f"{key}: file not publicly reachable")
			continue
		try:
			media_id, link = post()
		except instagram.InstagramError as e:
			failed.append(f"{key}: {e}")
			print(f"{key}: FAILED - {e}", flush=True)
			continue
		done[key] = {"media_id": media_id, "link": link,
					 "posted_at": dt.datetime.now(IST).isoformat(timespec="seconds")}
		done_file.write_text(json.dumps(done, indent=2), encoding="utf-8")
		print(f"{key}: posted {link}", flush=True)
		time.sleep(10)
	fb_jobs = [("carousel", lambda pid, pt: facebook.post_photos(
		pid, pt, [f"{base}/{p.name}" for p in photos], (folder / "carousel.txt").read_text(encoding="utf-8")))]
	if (folder / "reel.mp4").exists():
		fb_jobs.append(("reel", lambda pid, pt: facebook.post_reel(
			pid, pt, folder / "reel.mp4", (folder / "reel.txt").read_text(encoding="utf-8"))))
	if (folder / "story.jpg").exists():
		fb_jobs.append(("story", lambda pid, pt: facebook.post_story(pid, pt, f"{base}/story.jpg")))
	facebook.share(fb_jobs, folder, token, ig_id, cfg or {})
	if failed:
		raise SystemExit("Not posted: " + " | ".join(failed))
	print("Done: carousel, Reel and Story posted.")
