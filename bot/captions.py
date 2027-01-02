"""One Hinglish caption per Instagram post."""
from . import hashtags
from .page_cover import movers
from .text import date_text, inr, mood, pct, pointers, signed


def _dot(p):
	return "🟢" if p > 0 else ("🔴" if p < 0 else "⚪")


def _footer(cfg, tags):
	return [
		"",
		"💬 Kal market kaisa rahega? Comment mein batao",
		f"🔔 Roz ke closing update ke liye follow karo {cfg['instagram_handle']}",
		"",
		"⚠️ Sirf jaankari ke liye, ye investment advice nahi hai. Data: NSE/BSE prices via Yahoo Finance.",
		"",
		" ".join(tags[:5]),  # Instagram allows max 5 hashtags; chosen per post in hashtags.py
	]


def _index_caption(cfg, data, name, key):
	ix, b = data["indices"][name], data["boards"][name]
	lines = [
		f"{_dot(ix['pct'])} {name} Today | Closing {date_text(data['date'])}",
		f"{name} {inr(ix['close'])} par band, {pct(ix['pct'])} ({signed(ix['chg'])} pts)",
		"",
		"🚀 Top 5 Gainers:",
	]
	lines += [f"{i}. {x['name']} {pct(x['pct'])}" for i, x in enumerate(b["gainers"], 1)] or ["Aaj koi nahi"]
	lines += ["", "⬇️ Top 5 Losers:"]
	lines += [f"{i}. {x['name']} {pct(x['pct'])}" for i, x in enumerate(b["losers"], 1)] or ["Aaj koi nahi"]
	lines += ["", "📌 Key pointers:"] + [f"• {p}" for p in pointers(name, ix, b)]
	return "\n".join(lines + _footer(cfg, hashtags.index(data, name)))


def captions(cfg, data):
	"""One caption per post: {post key: text}."""
	d, ix = data["date"], data["indices"]
	out = {}

	lines = [f"📊 Share Market Closing Update | {date_text(d)}", mood(ix["Nifty 50"]["pct"]), ""]
	lines += [f"{_dot(s['pct'])} {n}: {inr(s['close'])} ({pct(s['pct'])})" for n, s in ix.items()]
	if data["sectors"]:
		best, worst = data["sectors"][0], data["sectors"][-1]
		lines += ["", f"🏆 Best sector: {best['name']} ({pct(best['pct'])})",
				  f"📉 Worst sector: {worst['name']} ({pct(worst['pct'])})"]
	lines += ["", "👉 Nifty 50, Sensex, Bank Nifty aur sectors ki poori detail hamari baaki posts mein"]
	out["overview"] = "\n".join(lines + _footer(cfg, hashtags.overview(data)))

	out["nifty50"] = _index_caption(cfg, data, "Nifty 50", "nifty50")
	out["sensex"] = _index_caption(cfg, data, "Sensex", "sensex")
	out["banknifty"] = _index_caption(cfg, data, "Bank Nifty", "banknifty")

	if data["sectors"]:
		secs = data["sectors"]
		lines = [f"🏭 Sector Performance | {date_text(d)}",
				 f"Aaj sabse aage {secs[0]['name']} ({pct(secs[0]['pct'])}), "
				 f"sabse peeche {secs[-1]['name']} ({pct(secs[-1]['pct'])})", ""]
		lines += [f"{_dot(x['pct'])} {x['name']}: {pct(x['pct'])}" for x in secs]
		up = sum(x["pct"] > 0 for x in secs)
		lines += ["", f"📌 {len(secs)} mein se {up} sectors green mein band hue."]
		out["sectors"] = "\n".join(lines + _footer(cfg, hashtags.sectors(data)))
	return out


def carousel(cfg, data):
	"""One caption for the 5-photo carousel."""
	d, ix = data["date"], data["indices"]
	lines = [f"📊 Share Market Closing Update | {date_text(d)}", mood(ix["Nifty 50"]["pct"]), ""]
	for name, s in ix.items():
		b = data["boards"][name]
		lines.append(f"{_dot(s['pct'])} {name}: {inr(s['close'])} ({pct(s['pct'])})")
		g, l = (b["gainers"] or [None])[0], (b["losers"] or [None])[0]
		if g or l:
			parts = ([f"🚀 {g['name']} {pct(g['pct'])}"] if g else []) + ([f"⬇️ {l['name']} {pct(l['pct'])}"] if l else [])
			lines.append("   " + " | ".join(parts))
	if data["sectors"]:
		best, worst = data["sectors"][0], data["sectors"][-1]
		lines += ["", f"🏆 Best sector: {best['name']} ({pct(best['pct'])})",
				  f"📉 Worst sector: {worst['name']} ({pct(worst['pct'])})"]
	lines += ["", "👉 Swipe karo: Nifty 50, Sensex, Bank Nifty ke top 5 gainers-losers aur saare sectors",
			  "💬 Aapka kaunsa share aaj chala? Comment mein batao 👇"]
	return "\n".join(lines + _footer(cfg, hashtags.overview(data)))


def reel(cfg, data):
	"""Caption for the daily Reel, which is now the one feed post (carousel photos go to Stories)."""
	d, ix = data["date"], data["indices"]
	p = ix["Nifty 50"]["pct"]
	top, _ = movers(data)
	if top:
		head = f"{'🚀' if top['pct'] >= 0 else '📉'} {top['name']} {pct(top['pct'])} | Aaj share market mein kya hua? 🔊 Sound on"
	else:
		why = "kyun gira" if p < 0 else "kyun chadha" if p > 0 else "kaisa raha"
		head = f"{'📉' if p < 0 else '📈'} Nifty {pct(p)} | Aaj share market {why}? 🔊 Sound on"
	lines = [head, f"Share market news today, {date_text(d)}: {mood(p)}", ""]
	for name, s in ix.items():
		b = data["boards"][name]
		lines.append(f"{_dot(s['pct'])} {name}: {inr(s['close'])} ({pct(s['pct'])})")
		g, l = (b["gainers"] or [None])[0], (b["losers"] or [None])[0]
		if g or l:
			parts = ([f"🚀 {g['name']} {pct(g['pct'])}"] if g else []) + ([f"⬇️ {l['name']} {pct(l['pct'])}"] if l else [])
			lines.append("   " + " | ".join(parts))
	if data["sectors"]:
		best, worst = data["sectors"][0], data["sectors"][-1]
		lines += ["", f"🏆 Best sector: {best['name']} ({pct(best['pct'])})",
				  f"📉 Worst sector: {worst['name']} ({pct(worst['pct'])})"]
	lines += ["", "📲 Top 5 gainers-losers aur saare sectors hamari Story mein",
			  "💬 Kal Nifty upar jayega ya neeche? Comment mein batao 👇",
			  "📤 Share karo un doston ke saath jo share market dekhte hain"]
	return "\n".join(lines + _footer(cfg, hashtags.reel(data)))
