"""Hinglish text: headline, key pointers per index, and the Instagram caption.

Every pointer is built only from the day's numbers, so nothing is guessed.
"""
from collections import Counter

from .market_lists import INDUSTRY_SHORT

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PSU_BANKS = {"SBIN", "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "INDIANB", "BANKINDIA"}
DAYS = ["Somvar", "Mangalvar", "Budhvar", "Guruvar", "Shukravar", "Shanivar", "Ravivar"]


def inr(x, dec=2):
	"""Indian digit grouping: 1,23,456.70"""
	neg = x < 0
	s = f"{abs(x):.{dec}f}"
	whole, _, frac = s.partition(".")
	if len(whole) > 3:
		head, tail = whole[:-3], whole[-3:]
		parts = []
		while len(head) > 2:
			parts.insert(0, head[-2:])
			head = head[:-2]
		if head:
			parts.insert(0, head)
		whole = ",".join(parts + [tail])
	out = whole + ("." + frac if frac else "")
	return ("-" if neg else "") + out


def signed(x, dec=2):
	return ("+" if x > 0 else "") + inr(x, dec)


def pct(x):
	return f"{'+' if x > 0 else ''}{x:.2f}%"


def date_text(d):
	return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def day_text(d):
	return f"{DAYS[d.weekday()]}, {date_text(d)}"


def mood(p):
	"""Headline from Nifty 50 % move."""
	if p >= 1.0:
		return "Bazaar mein zabardast tezi!"
	if p >= 0.3:
		return "Bazaar hare nishaan par band"
	if p > -0.3:
		return "Bazaar lagbhag flat band hua"
	if p > -1.0:
		return "Bazaar laal nishaan par band"
	return "Bazaar mein bhaari girawat!"


def industry(name):
	return INDUSTRY_SHORT.get(name, name)


def pointers(index_name, idx, board):
	pts = []
	adv, dec = board["adv"], board["dec"]
	if dec == 0 and adv:
		pts.append(f"Saare {adv} shares green mein band hue - har taraf kharidari dikhi.")
	elif adv == 0 and dec:
		pts.append(f"Saare {dec} shares red mein band hue - har taraf bikwali dikhi.")
	elif adv > dec:
		pts.append(f"{adv} shares green aur {dec} red mein band hue - zyada tar shares mein kharidari dikhi.")
	elif dec > adv:
		pts.append(f"{dec} shares red aur sirf {adv} green mein band hue - zyada tar shares mein bikwali rahi.")
	else:
		pts.append(f"{adv} shares green aur {dec} red - bazaar mein milajula mood raha.")

	g, l = board["gainers"], board["losers"]
	if idx["pct"] >= 0 and g:
		lead = " aur ".join(f"{x['name']} ({pct(x['pct'])})" for x in g[:2])
		pts.append(f"Index ko sabse zyada sahara {lead} se mila.")
	elif l:
		lead = " aur ".join(f"{x['name']} ({pct(x['pct'])})" for x in l[:2])
		pts.append(f"Index par sabse zyada dabaav {lead} ka raha.")

	theme = None
	many_sectors = len({x["industry"] for x in board["stocks"]}) > 1
	for group, word in (((g, "tezi"), (l, "girawat")) if many_sectors else ()):
		common = Counter(industry(x["industry"]) for x in group).most_common(1)
		if common and common[0][1] >= 2:
			theme = (common[0][0], word, common[0][1])
			break
	psu = [x["pct"] for x in board["stocks"] if x["symbol"] in PSU_BANKS]
	pvt = [x["pct"] for x in board["stocks"] if x["symbol"] not in PSU_BANKS]
	if index_name == "Bank Nifty" and psu and pvt:
		a, b = sum(psu) / len(psu), sum(pvt) / len(pvt)
		better = "Sarkari (PSU) banks" if a > b else "Private banks"
		pts.append(f"{better} aage rahe: PSU banks avg {pct(a)}, private banks avg {pct(b)}.")
	elif theme:
		pts.append(f"Top 5 {'gainers' if theme[1] == 'tezi' else 'losers'} mein {theme[2]} shares "
				   f"{theme[0]} sector ke - is sector mein {theme[1]} saaf dikhi.")
	else:
		rng = idx["high"] - idx["low"]
		pos = (idx["close"] - idx["low"]) / rng if rng > 0 else 0.5
		if pos >= 0.75:
			pts.append("Index din ke high ke paas band hua - aakhir tak kharidari bani rahi.")
		elif pos <= 0.25:
			pts.append("Index din ke low ke paas band hua - aakhir tak bikwali ka dabaav raha.")
		else:
			pts.append("Index din ki range ke beech mein band hua - upar-neeche dono taraf halchal rahi.")
	return pts[:3]
