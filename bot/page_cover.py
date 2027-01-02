"""Photo 1: market overview."""
from .slides import AMBER, CARD, CARD2, MUTED, TEXT, Slide, tone
from .text import day_text, inr, mood, pct


def cover(cfg, data):
	s = Slide(cfg, data["date"])
	n50 = data["indices"]["Nifty 50"]
	s.text(60, 150, "MARKET CLOSING UPDATE", 26, "SemiBold", AMBER)
	y = 192
	for line in s.wrap(mood(n50["pct"]), 56, "Bold", 960):
		s.text(60, y, line, 56, "Bold", TEXT)
		y += 72
	s.text(60, y + 6, day_text(data["date"]), 26, "Regular", MUTED)

	y = max(y + 70, 360)
	for name, ix in data["indices"].items():
		s.rect(60, y, 1020, y + 190, CARD)
		s.rect(60, y, 70, y + 190, tone(ix["pct"]), r=4)
		s.text(100, y + 26, name, 28, "Medium", MUTED)
		s.text(100, y + 68, inr(ix["close"]), 62, "Bold", TEXT)
		s.change_pill(990, y + 36, ix["pct"], ix["chg"], big=32)
		y += 206

	chips = []
	if data["sectors"]:
		chips += [("Best sector", data["sectors"][0]), ("Worst sector", data["sectors"][-1])]
	everyone = all_stocks(data)
	chips += [("Top gainer", everyone[0]), ("Top loser", everyone[-1])]
	for i, (label, item) in enumerate(chips):
		x0 = 60 + (i % 2) * 490
		y0 = y + (i // 2) * 128
		s.rect(x0, y0, x0 + 470, y0 + 114, CARD2)
		s.text(x0 + 28, y0 + 18, label, 21, "Medium", MUTED)
		s.text(x0 + 28, y0 + 52, s.fit(item["name"], 27, "SemiBold", 270), 27, "SemiBold", TEXT)
		s.text(x0 + 442, y0 + 66, pct(item["pct"]), 29, "Bold", tone(item["pct"]), anchor="rm")
	return s


def all_stocks(data):
	seen, everyone = set(), []
	for b in data["boards"].values():
		for x in b["stocks"]:
			if x["symbol"] not in seen:
				seen.add(x["symbol"])
				everyone.append(x)
	return sorted(everyone, key=lambda x: x["pct"], reverse=True)


def movers(data):
	"""The day's biggest mover (up or down) and the biggest one the other way."""
	s = all_stocks(data)
	if not s:
		return None, None
	top = max(s, key=lambda x: abs(x["pct"]))
	other = s[-1] if top is s[0] else s[0]
	return top, other
