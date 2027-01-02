"""Daily 9:16 Reel (Hindi voice-over + soft music, about 30 s) and Story picture, from the same closing data."""
import shutil
import subprocess

from PIL import Image, ImageDraw

from . import slides, voice
from .page_cover import all_stocks, movers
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


def hook(cfg, data):
	"""First card: the day's biggest stock move, big, so people stop scrolling. Nifty just below."""
	top, _ = movers(data)
	if not top:
		return index_hook(cfg, data)
	c = Card(cfg, data["date"])
	p = top["pct"]
	c.text(540, 280, "AAJ KA TOP MOVER", 44, "SemiBold", AMBER, anchor="mm")
	name = c.fit(top["name"], 92, "Bold", 940)
	c.text(540, 420, name, 92, "Bold", TEXT, anchor="mm")
	c.rect(80, 520, 1000, 900, soft(p), r=40)
	w = c.width(pct(p), 190, "Bold")
	x0 = 540 - (110 + 30 + w) / 2
	c.arrow(x0, 660, 110, p >= 0, tone(p))
	c.text(x0 + 140, 710, pct(p), 190, "Bold", tone(p), anchor="lm")
	c.text(540, 1010, "Aur Nifty ka kya haal?", 60, "Bold", TEXT, anchor="mm")
	n = data["indices"]["Nifty 50"]
	c.rect(80, 1090, 1000, 1290, CARD)
	c.text(130, 1190, "NIFTY 50", 44, "SemiBold", MUTED, anchor="lm")
	c.text(950, 1160, pct(n["pct"]), 64, "Bold", tone(n["pct"]), anchor="rm")
	c.text(950, 1235, inr(n["close"]), 34, "Medium", MUTED, anchor="rm")
	c.text(540, 1380, "Sound on karke suno", 40, "Medium", MUTED, anchor="mm")
	others = [(k, v) for k, v in data["indices"].items() if k != "Nifty 50"]
	for i, (nm, ix) in enumerate(others[:2]):
		x1 = 80 + i * 470
		c.rect(x1, 1460, x1 + 450, 1660, CARD)
		c.text(x1 + 225, 1520, nm, 36, "Medium", MUTED, anchor="mm")
		c.text(x1 + 225, 1595, pct(ix["pct"]), 60, "Bold", tone(ix["pct"]), anchor="mm")
	return c


def index_hook(cfg, data):
	"""Older first card (Nifty %), used if there is no stock list today."""
	c = Card(cfg, data["date"])
	n = data["indices"]["Nifty 50"]
	p = n["pct"]
	c.text(540, 300, "AAJ KA SHARE MARKET", 42, "SemiBold", AMBER, anchor="mm")
	c.text(540, 470, "NIFTY 50", 84, "Bold", TEXT, anchor="mm")
	c.rect(80, 560, 1000, 960, soft(p), r=40)
	w = c.width(pct(p), 170, "Bold")
	x0 = 540 - (100 + 30 + w) / 2
	c.arrow(x0, 720, 100, p >= 0, tone(p))
	c.text(x0 + 130, 760, pct(p), 170, "Bold", tone(p), anchor="lm")
	c.text(540, 900, f"{signed(n['chg'], 0)} pts  |  {inr(n['close'])}", 44, "SemiBold", TEXT, anchor="mm")
	y = 1060
	for line in c.wrap(mood(p), 64, "Bold", 940):
		c.text(540, y, line, 64, "Bold", TEXT, anchor="mm")
		y += 84
	c.text(540, y + 30, "Poora hisaab, sound on karke suno", 40, "Medium", MUTED, anchor="mm")
	y = max(y + 130, 1420)
	others = [(k, v) for k, v in data["indices"].items() if k != "Nifty 50"]
	for i, (name, ix) in enumerate(others[:2]):
		x0 = 80 + i * 470
		c.rect(x0, y, x0 + 450, y + 200, CARD)
		c.text(x0 + 225, y + 60, name, 36, "Medium", MUTED, anchor="mm")
		c.text(x0 + 225, y + 135, pct(ix["pct"]), 60, "Bold", tone(ix["pct"]), anchor="mm")
	return c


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


def make(cfg, data, folder, speak=voice.speak):
	"""Writes reel.mp4 (with Hindi voice-over when the voice service works) and story.jpg."""
	cards = [hook(cfg, data)] + [index_card(cfg, data, n) for n in data["indices"]]
	if data["sectors"]:
		cards.append(sector_card(cfg, data))
	cards.append(outro(cfg, data))
	frames = []
	for i, card in enumerate(cards):
		p = folder / f"reel_{i}.png"
		card.save(p)
		frames.append(p)
	story(cfg, data).save(folder / "story.jpg")
	ff, fade = ffmpeg(), 0.4

	clips = []
	who = cfg.get("reel_voice", voice.DEFAULT)
	try:
		clips = speak(voice.script(data, *movers(data)), folder, ff, who)
		durs = [max(sec + 0.35, 2.4) for _, sec in clips]
		print(f"Voice-over ready ({sum(sec for _, sec in clips):.1f} s)")
	except Exception as e:  # no voice today: keep the Reel, silent
		print(f"Voice-over skipped: {type(e).__name__}: {e}")
		clips = []
		durs = [2.2] + [3.0] * (len(frames) - 2) + [3.4]
	if len(durs) != len(frames):
		clips, durs = [], [2.2] + [3.0] * (len(frames) - 2) + [3.4]

	cmd = [ff, "-y", "-loglevel", "error"]
	for p, d in zip(frames, durs):
		cmd += ["-loop", "1", "-framerate", "30", "-t", f"{d:.2f}", "-i", str(p)]
	total = sum(durs) - fade * (len(frames) - 1)
	for path, _ in clips:
		cmd += ["-i", str(path)]
	bg = None
	if cfg.get("reel_music", True):
		try:
			bg = voice.music(total, folder / "music.wav")
			cmd += ["-i", str(bg)]
		except Exception as e:
			print(f"Music skipped: {type(e).__name__}: {e}")
			bg = None
	if not clips and not bg:
		cmd += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=48000:cl=stereo"]

	n = len(frames)
	chain = [f"[0:v]zoompan=z='min(zoom+0.0010,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
			 f":d=1:s={VW}x{VH}:fps=30,setsar=1,format=yuv420p[s0]"]
	chain += [f"[{i}:v]fps=30,setsar=1,format=yuv420p[s{i}]" for i in range(1, n)]
	prev, offset = "[s0]", 0.0
	for i in range(1, n):
		offset += durs[i - 1] - fade
		chain.append(f"{prev}[s{i}]xfade=transition=smoothleft:duration={fade}:offset={offset:.2f}[v{i}]")
		prev = f"[v{i}]"
	chain.append(f"{prev}format=yuv420p[v]")
	parts = []
	if clips:
		starts, t = [], 0.0
		for i, d in enumerate(durs):
			starts.append(t + (0.25 if i else 0.15))
			t += d - fade
		for k, st in enumerate(starts):
			ms = int(st * 1000)
			chain.append(f"[{n + k}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{k}]")
			parts.append(f"[a{k}]")
	if bg:
		level = 0.16 if clips else 0.6
		chain.append(f"[{n + len(clips)}:a]aresample=48000,aformat=channel_layouts=stereo,volume={level}[bg]")
		parts.append("[bg]")
	if parts:
		chain.append("".join(parts) + f"amix=inputs={len(parts)}:normalize=0:duration=longest,apad,atrim=0:{total:.2f}[a]")
		amap = "[a]"
	else:
		amap = f"{n}:a"
	cmd += ["-filter_complex", ";".join(chain), "-map", "[v]", "-map", amap,
			"-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", "30",
			"-c:a", "aac", "-b:a", "128k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(folder / "reel.mp4")]
	subprocess.run(cmd, check=True, timeout=600)
	for p in frames:
		p.unlink()
	for path, _ in clips:
		path.unlink(missing_ok=True)
	if bg:
		bg.unlink(missing_ok=True)
