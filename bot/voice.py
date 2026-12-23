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
		return f"आज निफ्टी {_p(p)} प्रतिशत चढ़ा! देखिए पूरा हाल।"
	if p <= -0.3:
		return f"आज निफ्टी {_p(p)} प्रतिशत टूटा! देखिए पूरा हाल।"
	return "आज बाज़ार लगभग सपाट बंद हुआ। देखिए पूरा हाल।"


def index_line(data, name):
	ix = data["indices"][name]
	way = "ऊपर" if ix["chg"] >= 0 else "नीचे"
	return f"{NAMES.get(name, name)} {inr(ix['close'], 0)} पर बंद, {abs(ix['chg']):.0f} अंक {way}।"


def sector_line(data):
	best, worst = data["sectors"][0], data["sectors"][-1]
	return f"{best['name']} सबसे आगे, {worst['name']} सबसे पीछे।"


OUTRO = "रोज़ के मार्केट अपडेट के लिए फ़ॉलो कीजिए।"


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
			await edge_tts.Communicate(t, VOICE, rate="+18%").save(str(folder / f"voice_{i}.mp3"))

	asyncio.run(asyncio.wait_for(run(), timeout=120))
	return [(folder / f"voice_{i}.mp3", duration(ffmpeg, folder / f"voice_{i}.mp3")) for i in range(len(lines))]
