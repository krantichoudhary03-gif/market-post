"""Daily market post.

  python -m bot.main build     fetch today's closing data, draw slides, write caption
  python -m bot.main publish   post each photo to Instagram as its own post
  python -m bot.main fii       evening FII/DII photo (then publish with POST_KIND=fii)
"""
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

import requests
import yaml

from . import captions, close_wait, facebook, fii, instagram, market_data, publisher, slide_pages

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(line_buffering=True)  # show every log line live, even if a run gets stopped


def output(key, value):
	"""Tell the GitHub workflow what happened."""
	path = os.environ.get("GITHUB_OUTPUT")
	if path:
		with open(path, "a") as f:
			f.write(f"{key}={value}\n")
	print(f"{key} = {value}", flush=True)


def load_cfg():
	cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
	cfg.update(yaml.safe_load((ROOT / "stocks.yaml").read_text(encoding="utf-8")))
	return cfg


def target_day():
	"""Normally today; POST_DATE=YYYY-MM-DD posts an earlier trading day."""
	given = os.environ.get("POST_DATE", "").strip()
	return dt.date.fromisoformat(given) if given else market_data.today_ist()


def day_dir(day):
	kind = os.environ.get("POST_KIND", "").strip()
	return ROOT / "posts" / (day.isoformat() + (f"-{kind}" if kind else ""))


def build():
	cfg = load_cfg()
	today = target_day()
	past = today < market_data.today_ist()
	folder = day_dir(today)
	done = read_done(folder)
	if "carousel" in done or "reel" in done or len(done) >= len(slide_pages.POSTS):
		output("status", "already_posted")
		return
	dry = os.environ.get("DRY_RUN", "").lower() == "true" or cfg.get("dry_run")
	wait = not past and os.environ.get("NO_WAIT") != "1"
	if wait and not dry and os.environ.get("ALLOW_EARLY") != "1":
		close_wait.sleep_until_close(today)
	if wait and not close_wait.wait_for_final(today):
		print("No trading today (weekend/holiday) - nothing to post.")
		output("status", "holiday")
		return
	data = market_data.build(cfg, today, wait=False)
	if data is None:
		print("No trading today (weekend/holiday) - nothing to post.")
		output("status", "holiday")
		return
	paths = slide_pages.make_all(cfg, data, folder)
	caps = captions.captions(cfg, data)
	for key, path in paths.items():
		path.with_suffix(".txt").write_text(caps[key], encoding="utf-8")
		print(f"\n===== {path.name} =====\n{caps[key]}")
	summary = {
		"date": today.isoformat(),
		"indices": {k: round(v["close"], 2) for k, v in data["indices"].items()},
		"change_pct": {k: round(v["pct"], 2) for k, v in data["indices"].items()},
		"lists": {k: b["list_source"] for k, b in data["boards"].items()},
	}
	(folder / "data.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
	if cfg.get("post_style") == "carousel":
		publisher.prepare(cfg, data, folder)
	print(f"\n{len(paths)} photos saved in {folder.relative_to(ROOT)}")
	output("status", "ready")


def read_done(folder):
	f = folder / "published.json"
	return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def publish():
	cfg = load_cfg()
	dry = os.environ.get("DRY_RUN", "").lower() == "true" or cfg.get("dry_run")
	today = target_day()
	folder = day_dir(today)
	photos = sorted(folder.glob("*_*.jpg"))  # 1_overview.jpg ... 5_sectors.jpg
	token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
	if not token:
		sys.exit("IG_ACCESS_TOKEN secret is missing - add it in GitHub > Settings > Secrets > Actions.")
	ig_id, username = instagram.account(token, str(cfg.get("instagram_user_id") or "").strip() or None)
	print(f"Instagram token OK: @{username}", flush=True)
	if dry:
		print(f"DRY RUN: {len(photos)} photos are ready, not posting to Instagram.")
		return

	repo, ref = os.environ["GITHUB_REPOSITORY"], os.environ["IMAGE_REF"]
	base = f"https://raw.githubusercontent.com/{repo}/{ref}/posts/{folder.name}"
	print(f"Posting to @{username}", flush=True)
	if cfg.get("post_style") == "carousel" and not os.environ.get("POST_KIND"):
		return publisher.daily(folder, base, token, ig_id, cfg)
	gap = float(cfg.get("minutes_between_posts", 2)) * 60
	# FII/DII goes to Stories from 2 Jan 2027 (feed photos only reached followers); fii_on_feed: true brings it back
	as_story = os.environ.get("POST_KIND") == "fii" and not cfg.get("fii_on_feed", False)
	done = read_done(folder)
	first = True
	for photo in photos:
		key = photo.stem.split("_", 1)[1]
		if key in done:
			print(f"{photo.name}: already posted, skipping")
			continue
		url = f"{base}/{photo.name}"
		for _ in range(6):  # Instagram must be able to download the photo
			if requests.head(url, timeout=20).status_code == 200:
				break
			time.sleep(10)
		else:
			sys.exit(f"Photo is not publicly reachable: {url}\nIs the GitHub repository Public?")
		if not first:
			time.sleep(gap)
		first = False
		caption = photo.with_suffix(".txt").read_text(encoding="utf-8")
		if as_story:
			media_id, link = instagram.post_story(token, url, ig_id)
		else:
			media_id, link = instagram.post_image(token, url, caption, ig_id)
		done[key] = {"media_id": media_id, "link": link,
					 "posted_at": dt.datetime.now(market_data.IST).isoformat(timespec="seconds")}
		# save after every post, so a re-run never posts the same photo twice
		(folder / "published.json").write_text(json.dumps(done, indent=2), encoding="utf-8")
		print(f"{photo.name}: posted {link}", flush=True)
	facebook.share([(p.stem.split("_", 1)[1], (lambda pid, pt, p=p: facebook.post_story(pid, pt, f"{base}/{p.name}"))
					if as_story else (lambda pid, pt, p=p: facebook.post_photos(
						pid, pt, [f"{base}/{p.name}"], p.with_suffix(".txt").read_text(encoding="utf-8"))))
					for p in photos], folder, token, ig_id, cfg)
	print(f"Done: {len(done)} posts today.")


if __name__ == "__main__":
	{"build": build, "publish": publish, "fii": lambda: fii.build(load_cfg(), target_day(), ROOT, output)}[sys.argv[1]]()
