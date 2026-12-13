"""Photo 5 (sectors) and the list of all 5 photos."""
from pathlib import Path

from .page_cover import cover
from .page_index import index_slide
from .slides import AMBER, CARD, LINE, MUTED, TEXT, Slide, soft, tone
from .text import pct


def sector_slide(cfg, data):
	s = Slide(cfg, data["date"])
	secs = data["sectors"]
	s.text(60, 140, "SECTOR PERFORMANCE", 30, "SemiBold", AMBER)
	s.text(60, 182, "Aaj kaunsa sector chamka?", 50, "Bold", TEXT)
	best, worst = secs[0], secs[-1]
	for i, (label, sec) in enumerate((("Sabse aage", best), ("Sabse peeche", worst))):
		x0 = 60 + i * 490
		s.rect(x0, 268, x0 + 470, 388, soft(sec["pct"]))
		s.text(x0 + 28, 286, label, 22, "Medium", MUTED)
		s.text(x0 + 28, 320, s.fit(sec["name"], 28, "SemiBold", 270), 28, "SemiBold", TEXT)
		s.text(x0 + 442, 334, pct(sec["pct"]), 30, "Bold", tone(sec["pct"]), anchor="rm")

	top, bottom = 420, 1262
	s.rect(60, top, 1020, bottom, CARD)
	n = len(secs)
	row = min(72, (bottom - top - 40) / n)
	mid, half = 700, 170
	m = max(abs(x["pct"]) for x in secs) or 1
	s.rect(mid - 1, top + 18, mid + 1, bottom - 18, LINE, r=0)
	y = top + 20 + ((bottom - top - 40) - row * n) / 2
	for sec in secs:
		cy = y + row / 2
		s.text(90, cy, s.fit(sec["name"], 24, "Medium", 330), 24, "Medium", TEXT, anchor="lm")
		L = max(half * abs(sec["pct"]) / m, 4)
		x0, x1 = (mid, mid + L) if sec["pct"] >= 0 else (mid - L, mid)
		s.rect(x0, cy - 13, x1, cy + 13, tone(sec["pct"]), r=6)
		s.text(990, cy, pct(sec["pct"]), 22, "Bold", tone(sec["pct"]), anchor="rm")
		y += row
	return s


POSTS = ["overview", "nifty50", "sensex", "banknifty", "sectors"]


def make_all(cfg, data, out_dir):
	"""One photo per post. Returns {post key: path}."""
	out_dir = Path(out_dir)
	out_dir.mkdir(parents=True, exist_ok=True)
	builders = {
		"overview": lambda: cover(cfg, data),
		"nifty50": lambda: index_slide(cfg, data, "Nifty 50"),
		"sensex": lambda: index_slide(cfg, data, "Sensex"),
		"banknifty": lambda: index_slide(cfg, data, "Bank Nifty"),
		"sectors": lambda: sector_slide(cfg, data),
	}
	paths = {}
	for i, key in enumerate(POSTS, 1):
		if key == "sectors" and not data["sectors"]:
			continue
		path = out_dir / f"{i}_{key}.jpg"
		builders[key]().save(path)
		paths[key] = path
	return paths
