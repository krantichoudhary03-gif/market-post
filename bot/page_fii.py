"""Evening photo: FII / DII cash-market activity (NSE provisional, NSE + BSE + MSEI combined)."""
from .slides import AMBER, CARD, CARD2, LINE, MUTED, TEXT, S, Slide, soft, tone
from .text import MONTHS, inr, signed


def cr(x):
	return f"{signed(x)} Cr"


def headline(fii, dii):
	f, d = fii["net"], dii["net"]
	if f >= 0 and d >= 0:
		return "FII aur DII dono ne kharida"
	if f < 0 and d < 0:
		return "FII aur DII dono ne becha"
	return "FII ne kharida, DII ne becha" if f >= 0 else "FII ne becha, DII ne kharida"


def fii_slide(cfg, data):
	s = Slide(cfg, data["date"])
	fii, dii = data["fii"], data["dii"]
	s.text(60, 140, "FII / DII ACTIVITY", 30, "SemiBold", AMBER)
	s.text(60, 182, headline(fii, dii), 48, "Bold", TEXT)
	s.text(60, 252, "Cash market  |  NSE + BSE + MSEI  |  ₹ crore (provisional)", 22, "Medium", MUTED)

	# two big cards: FII and DII
	for i, (name, sub, v) in enumerate((("FII / FPI", "Videshi niveshak", fii), ("DII", "Desi institutions", dii))):
		x0 = 60 + i * 490
		s.rect(x0, 300, x0 + 470, 640, CARD)
		s.rect(x0, 300, x0 + 8, 640, tone(v["net"]), r=4)
		s.text(x0 + 34, 326, name, 34, "Bold", TEXT)
		s.text(x0 + 34, 372, sub, 22, "Medium", MUTED)
		s.text(x0 + 34, 418, "Net", 22, "Medium", MUTED)
		if v["net"]:
			s.arrow(x0 + 34, 466, 30, v["net"] > 0, tone(v["net"]))
		s.text(x0 + 76, 460, s.fit(cr(v["net"]), 44, "Bold", 370), 44, "Bold", tone(v["net"]))
		s.rect(x0 + 24, 538, x0 + 446, 540, LINE, r=0)
		s.text(x0 + 34, 556, "Kharida", 22, "Medium", MUTED)
		s.text(x0 + 446 - 12, 556, f"{inr(v['buy'])} Cr", 24, "SemiBold", TEXT, anchor="ra")
		s.text(x0 + 34, 596, "Becha", 22, "Medium", MUTED)
		s.text(x0 + 446 - 12, 596, f"{inr(v['sell'])} Cr", 24, "SemiBold", TEXT, anchor="ra")

	# net comparison bars
	top, bottom = 668, 900
	s.rect(60, top, 1020, bottom, CARD)
	s.text(90, top + 26, "Aaj ka net flow", 26, "SemiBold", TEXT)
	mid, half = 600, 300
	m = max(abs(fii["net"]), abs(dii["net"])) or 1
	s.rect(mid - 1, top + 76, mid + 1, bottom - 22, LINE, r=0)
	for j, (name, v) in enumerate((("FII", fii["net"]), ("DII", dii["net"]))):
		cy = top + 104 + j * 66
		s.text(90, cy, name, 26, "SemiBold", TEXT, anchor="lm")
		L = max(half * abs(v) / m, 6)
		x0, x1 = (mid, mid + L) if v >= 0 else (mid - L, mid)
		s.rect(x0, cy - 18, x1, cy + 18, tone(v), r=8)
		lab = cr(v)
		if v >= 0:
			s.text(mid - 16, cy, lab, 24, "Bold", tone(v), anchor="rm")
		else:
			s.text(mid + 16, cy, lab, 24, "Bold", tone(v), anchor="lm")

	# FII + DII combined, and month so far
	comb = fii["net"] + dii["net"]
	s.rect(60, 924, 380, 1060, soft(comb))
	s.text(88, 946, "FII + DII kul", 22, "Medium", MUTED)
	s.text(88, 990, s.fit(cr(comb), 34, "Bold", 270), 34, "Bold", tone(comb))
	mtd = data.get("mtd")
	if mtd:
		d = data["date"]
		s.rect(400, 924, 1020, 1060, CARD2)
		s.text(428, 946, f"{MONTHS[d.month - 1]} {d.year} mein ab tak ({d.day} {MONTHS[d.month - 1]} tak)",
			   22, "Medium", MUTED)
		s.text(428, 990, "FII", 24, "SemiBold", TEXT)
		s.text(488, 988, cr(mtd["fii"]), 28, "Bold", tone(mtd["fii"]))
		s.text(720, 990, "DII", 24, "SemiBold", TEXT)
		s.text(780, 988, s.fit(cr(mtd["dii"]), 28, "Bold", 225), 28, "Bold", tone(mtd["dii"]))

	# plain-language pointers
	s.rect(60, 1084, 1020, 1262, CARD)
	s.text(90, 1104, "AAJ KA MATLAB", 22, "SemiBold", AMBER)
	y = 1146
	for line in data["pointers"]:
		s.d.ellipse([(92) * S, (y + 13) * S, (102) * S, (y + 23) * S], fill=AMBER)
		for k, part in enumerate(s.wrap(line, 24, "Regular", 870)):
			s.text(118, y, part, 24, "Regular", TEXT)
			y += 34
		y += 10
	return s


def pointers(fii, dii):
	def act(v):
		return "kharide" if v >= 0 else "beche"
	f, d = fii["net"], dii["net"]
	out = [f"FII ne net ₹{inr(abs(f))} Cr ke shares {act(f)}, DII ne net ₹{inr(abs(d))} Cr ke {act(d)}."]
	comb = f + d
	out.append(f"Dono ko milakar institutions ki net {'kharid' if comb >= 0 else 'bikri'} ₹{inr(abs(comb))} Cr rahi.")
	return out
