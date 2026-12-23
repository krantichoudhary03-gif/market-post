"""Hindi voice-over for the daily Reel (free Microsoft neural voice via edge-tts).
If the voice service fails, the Reel is still made, just without voice."""
import asyncio
import re
import subprocess

from .text import inr

VOICE = "hi-IN-MadhurNeural"
NAMES = {"Nifty 50": "निफ्टी फिफ्टी", "Sensex": "सेंसेक्स", "Bank Nifty": "बैंक निफ्टी"}


def _p(x):
	return f"{abs(x):.2f}".rstrip("0").rstrip(".")


def hook_line(data):
	p = data["indices"]["Nifty 50"]["pct"]
	if p >= 0.3:
		return f"आज शेयर बाज़ार में तेज़ी रही! निफ्टी {_p(p)} प्रतिशत चढ़कर बंद हुआ। पूरा हाल देखिए।"
	if p <= -0.3:
		return f"आज शेयर बाज़ार में गिरावट रही! निफ्टी {_p(p)} प्रतिशत टूटकर बंद हुआ। पूरा हाल देखिए।"
	move = "बढ़त" if p >= 0 else "गिरावट"
	return f"आज शेयर बाज़ार लगभग सपाट बंद हुआ। निफ्टी में {_p(p)} प्रतिशत की हल्की {move} रही।"


def index_line(data, name):
	ix, b = data["indices"][name], data["boards"][name]
	way = "ऊपर" if ix["chg"] >= 0 else "नीचे"
	s = f"{NAMES.get(name, name)} {inr(ix['close'], 0)} पर बंद हुआ, {abs(ix['chg']):.0f} अंक {way}।"
	g, l = (b["gainers"] or [None])[0], (b["losers"] or [None])[0]
	if g:
		s += f" सबसे ज़्यादा चढ़ा {g['name']},"
	if l:
		s += f" और सबसे ज़्यादा गिरा {l['name']}।"
	return s.rstrip(",") + ("" if s.endswith("।") else "।")


def sector_line(data):
	best, worst = data["sectors"][0], data["sectors"][-1]
	return f"सेक्टर्स में {best['name']} सबसे आगे रहा, और {worst['name']} सबसे पीछे।"


OUTRO = "ऐसे ही रोज़ के शेयर मार्केट अपडेट के लिए, मार्केटबिज़ इंडिया को फ़ॉलो कीजिए।"


def script(data):
	"""One line per Reel card: hook, each index, sectors (if any), outro."""
	lines = [hook_line(data)] + [index_line(data, n) for n in data["indices"]]
	if data["sectors"]:
		lines.append(sector_line(data))
	return lines + [OUTRO]


def duration(ffmpeg, path):
	out = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True).stderr
	h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
	return int(h) * 3600 + int(m) * 60 + float(s)


def speak(lines, folder, ffmpeg):
	"""Writes voice_<i>.mp3 per line; returns list of (path, seconds)."""
	import edge_tts

	async def run():
		for i, t in enumerate(lines):
			await edge_tts.Communicate(t, VOICE, rate="+8%").save(str(folder / f"voice_{i}.mp3"))

	asyncio.run(asyncio.wait_for(run(), timeout=120))
	return [(folder / f"voice_{i}.mp3", duration(ffmpeg, folder / f"voice_{i}.mp3")) for i in range(len(lines))]
