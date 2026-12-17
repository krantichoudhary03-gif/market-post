"""Daily 9:16 Reel (about 15 s, silent) and Story picture, drawn from the same closing data."""
import shutil
import subprocess

from PIL import Image, ImageDraw

from . import slides
from .page_cover import all_stocks
from .slides import AMBER, CARD, CARD2, LINE, MUTED, TEXT, Slide, soft, tone
from .text import date_text, inr, mood, pct, signed

VW, VH, S = 1080, 1920, slides.S


class Card(Slide):
	"""A 1080 x 1920 page with the same look as the photos."""

	def __init__(self, cfg, date):
		self.img = Image.new("RGB", (VW * S, VH * S))
		d = self.d = ImageDraw.Draw(self.img)
		for y in range(VH * S):
			t = y / (VH * S)
			d.line([(0, y), (VW * S, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(slides.BG_TOP, slides.BG_BOT)))
		self.rect(0, 0, VW, 150, slides.LOGO_GREEN, r=0)
		self.rect(0, 150, VW, 156, (222, 184, 74), r=0)
		self.logo(96, 75, 40)
		self.text(152, 52, cfg["brand_name"].upper(), 34, "Bold", (232, 196, 92))
		self.text(1020, 56, date_text(date), 28, "Medium", (214, 232, 220), anchor="ra")
		self.text(540, 1850, cfg["instagram_handle"], 30, "SemiBold", MUTED, anchor="mm")

	def save(self, path):
		self.img.resize((VW, VH), Image.LANCZOS).save(path, quality=92)


def intro(cfg, data):
	c = Card(cfg, data["date"])
	c.text(540, 330, "AAJ MARKET", 40, "SemiBold", AMBER, anchor="mm")
	c.text(540, 420, "KAISA BAND HUA?", 76, "Bold", TEXT, anchor="mm")
	y = 560
	for line in c.wrap(mood(data["indices"]["Nifty 50"]["pct"]), 46, "SemiBold", 900):
		c.text(540, y, line, 46, "SemiBold", TEXT, anchor="mm")
		y += 64
	y = max(y + 60, 760)
	for name, ix in data["indices"].items():
		c.rect(70, y, 1010, y + 230, CARD)
		c.rect(70, y, 82, y + 230, tone(ix["pct"]), r=4)
		c.text(116, y + 34, name, 32, "Medium", MUTED)
		c.text(116, y + 84, inr(ix["close"]), 72, "Bold", TEXT)
		c.change_pill(980, y + 52, ix["pct"], ix["chg"], big=38)
		y += 260
	return c


def index_card(cfg, data, name):
	c = Card(cfg, data["date"])
	ix, b = data["indices"][name], data["boards"][name]
	c.text(540, 300, name.upper(), 44, "SemiBold", AMBER, anchor="mm")
	c.text(540, 420, inr(ix["close"]), 110, "Bold", TEXT, anchor="mm")
	c.text(540, 540, f"{pct(ix['pct'])}  ({signed(ix['chg'])} pts)", 46, "Bold", tone(ix["pct"]), anchor="mm")
	for k, (title, rows) in enumerate((("TOP GAINERS", b["gainers"][:4]), ("TOP LOSERS", b["losers"][:4]))):
		top = 640 + k * 560
		c.rect(70, top, 1010, top + 520, CARD)
		c.text(110, top + 36, title, 30, "SemiBold", AMBER)
		for i, x in enumerate(rows or []):
			y = top + 130 + i * 92
			c.text(110, y, c.fit(x["name"], 36, "Medium", 600), 36, "Medium", TEXT, anchor="lm")
			c.text(970, y, pct(x["pct"]), 38, "Bold", tone(x["pct"]), anchor="rm")
		if not rows:
			c.text(110, top + 130, "Aaj koi nahi", 34, "Medium", MUTED, anchor="lm")
	return c


def sector_card(cfg, data):
	c = Card(cfg, data["date"])
	secs = data["sectors"]
	c.text(540, 300, "SECTORS", 44, "SemiBold", AMBER, anchor="mm")
	c.text(540, 390, "Kaun chamka, kaun phisla?", 56, "Bold", TEXT, anchor="mm")
	rows = secs[:4] + secs[-3:] if len(secs) > 7 else secs
	top = 480
	c.rect(70, top, 1010, top + 40 + 106 * len(rows), CARD)
	m = max(abs(x["pct"]) for x in rows) or 1
	for i, sec in enumerate(rows):
		y = top + 73 + i * 106
		c.text(110, y, c.fit(sec["name"], 34, "Medium", 380), 34, "Medium", TEXT, anchor="lm")
		L = max(190 * abs(sec["pct"]) / m, 6)
		mid = 650
		x0, x1 = (mid, mid + L) if sec["pct"] >= 0 else (mid - L, mid)
		c.rect(x0, y - 18, x1, y + 18, tone(sec["pct"]), r=8)
		c.text(985, y, pct(sec["pct"]), 30, "Bold", tone(sec["pct"]), anchor="rm")
	return c


def outro(cfg, data):
	c = Card(cfg, data["date"])
	everyone = all_stocks(data)
	c.text(540, 420, "AAJ KE STARS", 44, "SemiBold", AMBER, anchor="mm")
	for i, (label, x) in enumerate((("Top gainer", everyone[0]), ("Top loser", everyone[-1]))):
		top = 500 + i * 250
		c.rect(70, top, 1010, top + 220, soft(x["pct"]))
		c.text(110, top + 40, label, 32, "Medium", MUTED)
		c.text(110, top + 100, c.fit(x["name"], 48, "Bold", 600), 48, "Bold", TEXT)
		c.text(970, top + 130, pct(x["pct"]), 56, "Bold", tone(x["pct"]), anchor="rm")
	c.text(540, 1180, "Roz market closing update", 46, "Bold", TEXT, anchor="mm")
	c.text(540, 1250, "4 baje se pehle, sabse pehle", 36, "Medium", MUTED, anchor="mm")
	c.rect(190, 1360, 890, 1480, slides.LOGO_GREEN, r=60)
	c.text(540, 1420, "FOLLOW " + cfg["instagram_handle"], 40, "Bold", (232, 196, 92), anchor="mm")
	c.text(540, 1600, "Share karo un doston ke saath", 36, "Medium", TEXT, anchor="mm")
	c.text(540, 1650, "jo share market dekhte hain", 36, "Medium", TEXT, anchor="mm")
	return c


def story(cfg, data):
	c = intro(cfg, data)
	c.rect(70, 1560, 1010, 1790, CARD2)
	c.text(540, 1620, "Kal Nifty upar jayega ya neeche?", 42, "Bold", TEXT, anchor="mm")
	c.text(540, 1690, "Neeche poll mein batao", 34, "Medium", MUTED, anchor="mm")
	return c


def ffmpeg():
	path = shutil.which("ffmpeg")
	if path:
		return path
	import imageio_ffmpeg
	return imageio_ffmpeg.get_ffmpeg_exe()


def make(cfg, data, folder):
	"""Writes reel.mp4 and story.jpg into folder."""
	cards = [intro(cfg, data)] + [index_card(cfg, data, n) for n in data["indices"]]
	if data["sectors"]:
		cards.append(sector_card(cfg, data))
	cards.append(outro(cfg, data))
	frames = []
	for i, card in enumerate(cards):
		p = folder / f"reel_{i}.png"
		card.save(p)
		frames.append(p)
	story(cfg, data).save(folder / "story.jpg")

	hold, fade = 3.0, 0.4
	durs = [2.6] + [hold] * (len(frames) - 2) + [3.4]
	cmd = [ffmpeg(), "-y", "-loglevel", "error"]
	for p, d in zip(frames, durs):
		cmd += ["-loop", "1", "-framerate", "30", "-t", str(d), "-i", str(p)]
	total = sum(durs) - fade * (len(frames) - 1)
	cmd += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=48000:cl=stereo"]
	chain, prev, offset = [], "[0:v]", 0.0
	for i in range(1, len(frames)):
		offset += durs[i - 1] - fade
		out = f"[v{i}]"
		chain.append(f"{prev}[{i}:v]xfade=transition=smoothleft:duration={fade}:offset={offset:.2f}{out}")
		prev = out
	chain.append(f"{prev}format=yuv420p[v]")
	cmd += ["-filter_complex", ";".join(chain), "-map", "[v]", "-map", f"{len(frames)}:a",
			"-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", "30",
			"-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(folder / "reel.mp4")]
	subprocess.run(cmd, check=True)
	for p in frames:
		p.unlink()
