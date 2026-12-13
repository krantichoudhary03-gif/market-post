"""Draw the 6 Instagram carousel slides (1080 x 1350, 4:5)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .text import date_text, pct, signed

FONTS = Path(__file__).resolve().parent.parent / "fonts"
W, H, S = 1080, 1350, 2  # draw at 2x, then shrink for smooth edges

BG_TOP, BG_BOT = (9, 15, 31), (16, 28, 54)
CARD, CARD2, LINE = (20, 31, 58), (27, 40, 72), (40, 55, 92)
TEXT, MUTED = (241, 245, 249), (148, 163, 184)
GREEN, RED, AMBER, GREY = (34, 197, 94), (244, 68, 68), (245, 179, 1), (100, 116, 139)
GREEN_SOFT, RED_SOFT = (17, 58, 46), (66, 26, 36)

_font_cache = {}


FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-{}.ttf"


def _font_file(weight):
	"""Poppins (free, Open Font License) is downloaded once if it is not in fonts/."""
	path = FONTS / f"Poppins-{weight}.ttf"
	if not path.exists():
		import requests
		FONTS.mkdir(exist_ok=True)
		r = requests.get(FONT_URL.format(weight), timeout=60)
		r.raise_for_status()
		path.write_bytes(r.content)
	return path


def font(size, weight="Regular"):
	weight = {"SemiBold": "Bold"}.get(weight, weight)
	key = (size, weight)
	if key not in _font_cache:
		_font_cache[key] = ImageFont.truetype(str(_font_file(weight)), int(size * S))
	return _font_cache[key]


def tone(p):
	return GREEN if p > 0 else RED if p < 0 else GREY


def soft(p):
	return GREEN_SOFT if p > 0 else RED_SOFT if p < 0 else CARD2


class Slide:
	def __init__(self, cfg, date):
		self.img = Image.new("RGB", (W * S, H * S))
		d = ImageDraw.Draw(self.img)
		for y in range(H * S):  # vertical gradient
			t = y / (H * S)
			d.line([(0, y), (W * S, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOT)))
		self.d = d
		self.text(60, 52, cfg["brand_name"].upper(), 28, "Bold", AMBER)
		self.text(1020, 56, date_text(date), 24, "Medium", MUTED, anchor="ra")
		self.rect(60, 108, 1020, 110, LINE, r=0)
		self.text(60, 1300, cfg["instagram_handle"], 22, "Medium", MUTED, anchor="lm")
		self.text(1020, 1300, "Sirf jaankari ke liye, investment advice nahi",
				  18, "Regular", GREY, anchor="rm")

	# --- drawing helpers (logical coordinates) ---
	def text(self, x, y, s, size, weight="Regular", fill=TEXT, anchor="la"):
		self.d.text((x * S, y * S), s, font=font(size, weight), fill=fill, anchor=anchor)

	def width(self, s, size, weight="Regular"):
		return self.d.textlength(s, font=font(size, weight)) / S

	def fit(self, s, size, weight, maxw):
		if self.width(s, size, weight) <= maxw:
			return s
		while s and self.width(s + "...", size, weight) > maxw:
			s = s[:-1]
		return s.rstrip() + "..."

	def wrap(self, s, size, weight, maxw):
		lines, cur = [], ""
		for word in s.split():
			test = (cur + " " + word).strip()
			if self.width(test, size, weight) <= maxw:
				cur = test
			else:
				lines.append(cur)
				cur = word
		return lines + ([cur] if cur else [])

	def rect(self, x0, y0, x1, y1, fill, r=22, outline=None, w=0):
		self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill,
								 outline=outline, width=w * S)

	def arrow(self, x, y, size, up, fill):
		h = size * 0.8
		pts = [(x, y + h), (x + size / 2, y), (x + size, y + h)] if up else \
			  [(x, y), (x + size / 2, y + h), (x + size, y)]
		self.d.polygon([(a * S, b * S) for a, b in pts], fill=fill)

	def change_pill(self, x_right, y, p, chg, big=34):
		"""Coloured pill with arrow + % and the points change under it."""
		label = pct(p)
		w = self.width(label, big, "Bold") + 70
		self.rect(x_right - w, y, x_right, y + big * 1.75, soft(p), r=big)
		if p != 0:
			self.arrow(x_right - w + 22, y + big * 0.55, big * 0.6, p > 0, tone(p))
		self.text(x_right - 22, y + big * 0.88, label, big, "Bold", tone(p), anchor="rm")
		self.text(x_right - 8, y + big * 1.75 + 10, f"{signed(chg)} pts", big * 0.7, "Medium", tone(p), anchor="ra")

	def save(self, path):
		self.img.resize((W, H), Image.LANCZOS).save(path, "JPEG", quality=92)
