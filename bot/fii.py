"""Evening FII/DII post: NSE provisional cash-market data (NSE + BSE + MSEI combined).

NSE publishes it around 6-7 PM IST. The bot waits for a figure dated today; it never posts an
older day's numbers as today's. A saved posts/<date>-fii/data.json (for back-dated posts) is used as is.
"""
import datetime as dt
import json
import time

import requests

from . import hashtags, page_fii
from .market_data import IST, log
from .text import MONTHS, date_text, inr

NSE = "https://www.nseindia.com"
API = NSE + "/api/fiidiiTradeReact"
HEADERS = {
	"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
				  "Chrome/131.0 Safari/537.36",
	"Accept": "application/json, text/plain, */*",
	"Accept-Language": "en-US,en;q=0.9",
	"Referer": NSE + "/reports/fii-dii",
}


def num(x):
	return float(str(x).replace(",", "").strip())


def fetch():
	"""Latest NSE FII/DII report: (date, {"fii": {...}, "dii": {...}})."""
	s = requests.Session()
	s.headers.update(HEADERS)
	s.get(NSE + "/reports/fii-dii", timeout=20)  # sets the cookies the API wants
	rows = s.get(API, timeout=20).json()
	out, day = {}, None
	for r in rows:
		cat = str(r.get("category", "")).upper()
		key = "fii" if "FII" in cat or "FPI" in cat else "dii" if "DII" in cat else None
		if key:
			out[key] = {"buy": num(r["buyValue"]), "sell": num(r["sellValue"]), "net": num(r["netValue"])}
			day = dt.datetime.strptime(r["date"], "%d-%b-%Y").date()
	if set(out) != {"fii", "dii"}:
		raise RuntimeError(f"Unexpected NSE reply: {rows}")
	return day, out


def wait_for(today, start=(18, 30), until=(21, 30), gap=300):
	"""Poll NSE until it shows `today`. Returns the figures, or None (holiday / not published)."""
	wake = dt.datetime.combine(today, dt.time(*start), IST)
	left = (wake - dt.datetime.now(IST)).total_seconds()
	if left > 0:
		log(f"NSE FII/DII data ka intezaar: {left / 60:.0f} min (till {wake:%H:%M})")
		time.sleep(left)
	end = dt.datetime.combine(today, dt.time(*until), IST)
	while True:
		try:
			day, figs = fetch()
			log(f"NSE FII/DII report date: {day}")
			if day == today:
				return figs
			if day > today:
				return None
		except Exception as e:  # NSE often refuses a request; try again
			log(f"NSE request failed: {e}")
		if dt.datetime.now(IST) >= end:
			return None
		time.sleep(gap)


def month_so_far(root, today, figs):
	"""Add today's net to posts/fii_history.json and return this month's running total."""
	path = root / "posts" / "fii_history.json"
	hist = json.loads(path.read_text()) if path.exists() else {}
	hist[today.isoformat()] = {"fii": figs["fii"]["net"], "dii": figs["dii"]["net"]}
	path.write_text(json.dumps(dict(sorted(hist.items())), indent=1))
	month = [v for k, v in hist.items() if k[:7] == today.isoformat()[:7] and k <= today.isoformat()]
	return {"fii": round(sum(v["fii"] for v in month), 2), "dii": round(sum(v["dii"] for v in month), 2)}


def caption(cfg, d, figs, mtd):
	f, di = figs["fii"], figs["dii"]
	dot = lambda v: "🟢" if v >= 0 else "🔴"
	sg = lambda v: ("+" if v >= 0 else "-") + "₹" + inr(abs(v))
	lines = [
		f"📊 FII DII Data Today | {date_text(d)}",
		page_fii.headline(f, di),
		"",
		f"{dot(f['net'])} FII: {sg(f['net'])} Cr (Kharida ₹{inr(f['buy'])} Cr | Becha ₹{inr(f['sell'])} Cr)",
		f"{dot(di['net'])} DII: {sg(di['net'])} Cr (Kharida ₹{inr(di['buy'])} Cr | Becha ₹{inr(di['sell'])} Cr)",
		f"➡️ FII + DII kul: {sg(f['net'] + di['net'])} Cr",
		"",
		f"📅 {MONTHS[d.month - 1]} mein ab tak: FII {sg(mtd['fii'])} Cr, DII {sg(mtd['dii'])} Cr",
		"",
		"💬 Kal market pe iska kya asar hoga? Comment mein batao",
		f"🔔 Roz ke FII/DII update ke liye follow karo {cfg['instagram_handle']}",
		"",
		"⚠️ Sirf jaankari ke liye, ye investment advice nahi hai. Data: NSE provisional (NSE + BSE + MSEI), cash market.",
		"",
		" ".join(hashtags.fii(None)),
	]
	return "\n".join(lines)


def build(cfg, today, root, output):
	folder = root / "posts" / f"{today.isoformat()}-fii"
	done = folder / "published.json"
	if done.exists() and "fii" in json.loads(done.read_text()):
		output("status", "already_posted")
		return
	saved = folder / "data.json"
	if saved.exists():  # back-dated post with figures saved by hand
		figs = json.loads(saved.read_text())
	elif today < dt.datetime.now(IST).date():
		day, figs = fetch()
		if day != today:
			output("status", "not_available")
			return
	else:
		figs = wait_for(today)
		if not figs:
			print("No FII/DII figures for today (holiday, or NSE did not publish).")
			output("status", "holiday")
			return
	figs = {k: figs[k] for k in ("fii", "dii")}
	folder.mkdir(parents=True, exist_ok=True)
	mtd = month_so_far(root, today, figs)
	data = {"date": today, **figs, "mtd": mtd, "pointers": page_fii.pointers(figs["fii"], figs["dii"])}
	page_fii.fii_slide(cfg, data).save(folder / "1_fii.jpg")
	text = caption(cfg, today, figs, mtd)
	(folder / "1_fii.txt").write_text(text, encoding="utf-8")
	saved.write_text(json.dumps(figs, indent=1))
	print(text)
	output("status", "ready")
