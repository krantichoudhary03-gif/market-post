"""Photos 2-4: Nifty 50, Sensex, Bank Nifty."""
from .slides import AMBER, CARD, CARD2, GREEN, GREY, MUTED, RED, TEXT, S, Slide
from .text import inr, pct, pointers


def index_slide(cfg, data, name):
	s = Slide(cfg, data["date"])
	ix, board = data["indices"][name], data["boards"][name]
	s.text(60, 140, name.upper(), 30, "SemiBold", AMBER)
	s.text(60, 180, inr(ix["close"]), 80, "Bold", TEXT)
	s.change_pill(1020, 166, ix["pct"], ix["chg"], big=36)

	stats = [("Open", ix["open"]), ("High", ix["high"]), ("Low", ix["low"]), ("Prev Close", ix["prev"])]
	bw = (960 - 3 * 16) / 4
	for i, (label, v) in enumerate(stats):
		x0 = 60 + i * (bw + 16)
		s.rect(x0, 300, x0 + bw, 396, CARD, r=18)
		s.text(x0 + 20, 316, label, 19, "Medium", MUTED)
		s.text(x0 + 20, 346, inr(v), 26, "SemiBold", TEXT)

	# advance / decline bar
	tot = max(board["adv"] + board["dec"] + board["unch"], 1)
	s.text(60, 420, f"{board['adv']} shares green", 22, "SemiBold", GREEN)
	s.text(1020, 420, f"{board['dec']} shares red", 22, "SemiBold", RED, anchor="ra")
	s.text(540, 420, f"Total {tot}", 20, "Regular", MUTED, anchor="ma")
	gx = 60 + 960 * board["adv"] / tot
	rx = 1020 - 960 * board["dec"] / tot
	s.rect(60, 462, 1020, 478, GREY, r=8)
	if board["adv"]:
		s.rect(60, 462, gx, 478, GREEN, r=8)
	if board["dec"]:
		s.rect(rx, 462, 1020, 478, RED, r=8)

	for col, (title, rows, colr) in enumerate((("TOP 5 GAINERS", board["gainers"], GREEN),
												("TOP 5 LOSERS", board["losers"], RED))):
		x0 = 60 + col * 490
		x1 = x0 + 470
		s.text(x0 + 4, 506, title, 22, "Bold", colr)
		y = 546
		for i in range(5):
			s.rect(x0, y, x1, y + 64, CARD, r=16)
			if i < len(rows):
				r = rows[i]
				s.text(x0 + 20, y + 8, s.fit(r["name"], 23, "SemiBold", 280), 23, "SemiBold", TEXT)
				s.text(x0 + 20, y + 38, "₹" + inr(r["close"]), 17, "Regular", MUTED)
				s.text(x1 - 18, y + 32, pct(r["pct"]), 26, "Bold", colr, anchor="rm")
			elif i == len(rows):
				s.text(x0 + 20, y + 32, "Aaj aur koi share nahi", 20, "Regular", GREY, anchor="lm")
			y += 72

	y0 = 920
	s.rect(60, y0, 1020, 1262, CARD2)
	s.text(90, y0 + 22, "AAJ KE KEY POINTERS", 22, "Bold", AMBER)
	y = y0 + 66
	for p in pointers(name, ix, board):
		lines = s.wrap(p, 25, "Regular", 860)
		s.d.ellipse([92 * S, (y + 14) * S, 102 * S, (y + 24) * S], fill=AMBER)
		for line in lines:
			if y > 1218:
				break
			s.text(118, y, line, 25, "Regular", TEXT)
			y += 37
		y += 14
	return s
