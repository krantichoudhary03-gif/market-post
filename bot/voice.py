"""Hindi voice-over and background music for the daily Reel.
Voice: free Microsoft neural voices via edge-tts. Music: a soft beat made in code (no copyright).
If the voice service fails, the Reel still goes out with just the music."""
import math
import re
import subprocess
import sys
import wave

from .text import inr

VOICES = {"swara": "hi-IN-SwaraNeural", "madhur": "hi-IN-MadhurNeural"}
DEFAULT = "swara"
NAMES = {"Nifty 50": "Nifty fifty", "Sensex": "Sensex", "Bank Nifty": "Bank Nifty"}


def _p(x):
	return f"{abs(x):.2f}".rstrip("0").rstrip(".")


def _n(x):
	return inr(abs(x), 0)


def hook_line(data, mover=None):
	"""Hinglish lines: Hindi words in Devanagari, English words in Latin, so both sound natural."""
	if mover:
		up = mover["pct"] >= 0
		return (f"आज {mover['name']} {_p(mover['pct'])} percent {'उछला' if up else 'टूटा'}! "
				"और Nifty का क्या हाल रहा? चलिए देखते हैं।")
	p = data["indices"]["Nifty 50"]["pct"]
	if p <= -1:
		s = f"आज market में भारी selling! Nifty पूरे {_p(p)} percent टूटा।"
	elif p <= -0.3:
		s = f"आज market red में बंद हुआ! Nifty {_p(p)} percent नीचे।"
	elif p < 0.3:
		s = "आज market दिन भर ऊपर-नीचे होता रहा, और almost flat बंद हुआ।"
	elif p < 1:
		s = f"आज market green में बंद हुआ! Nifty {_p(p)} percent ऊपर।"
	else:
		s = f"आज market में ज़बरदस्त तेज़ी! Nifty पूरे {_p(p)} percent उछला।"
	return s


def index_lines(data):
	ixs = data["indices"]
	names = list(ixs)
	first = ixs[names[0]]
	biggest = max(names[1:], key=lambda k: abs(ixs[k]["pct"])) if len(names) > 1 else None
	lines = []
	for k, name in enumerate(names):
		ix, n = ixs[name], NAMES.get(name, name)
		up = ix["chg"] >= 0
		if k == 0:
			lines.append(f"{n} {_n(ix['chg'])} points {'चढ़कर' if up else 'गिरकर'} {_n(ix['close'])} पर बंद हुआ।")
			continue
		if name == biggest and abs(ix["pct"]) > abs(first["pct"]):
			what = "तेज़ी" if up else "मार"
			lines.append(f"और सबसे ज़्यादा {what} {n} में, पूरे {_n(ix['chg'])} points {'up' if up else 'down'}!")
		elif up == (first["chg"] >= 0):
			lines.append(f"{n} भी {_n(ix['chg'])} points {'चढ़ा' if up else 'फिसला'}।")
		else:
			lines.append(f"वहीं {n} उलटा {_n(ix['chg'])} points {'ऊपर' if up else 'नीचे'} रहा।")
	return lines


def sector_line(data):
	best, worst = data["sectors"][0], data["sectors"][-1]
	return f"Sectors में {best['name']} सबसे आगे रहा, और {worst['name']} सबसे पीछे।"


def outro_line(data, other=None):
	s = ""
	if other:
		if other["pct"] >= 0:
			s = f"और आज का hero रहा {other['name']}, {_p(other['pct'])} percent ऊपर! "
		else:
			s = f"और सबसे ज़्यादा गिरा {other['name']}, {_p(other['pct'])} percent नीचे। "
	return s + "कल market कैसा रहेगा? Comment करो, और follow करो!"


def script(data, mover=None, other=None):
	"""One line per Reel card: hook, each index, sectors (if any), outro."""
	lines = [hook_line(data, mover)] + index_lines(data)
	if data["sectors"]:
		lines.append(sector_line(data))
	return lines + [outro_line(data, other)]


def duration(ffmpeg, path):
	out = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True).stderr
	h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
	return int(h) * 3600 + int(m) * 60 + float(s)


def speak(lines, folder, ffmpeg, voice=DEFAULT):
	"""Writes voice_<i>.mp3 per line; returns list of (path, seconds).
	Each line runs in its own process with a hard time limit, so a stuck voice service
	can never hold up the day's posts (31 Dec and 1 Jan runs hung here)."""
	name = VOICES.get(voice, voice)
	out = []
	for i, t in enumerate(lines):
		path = folder / f"voice_{i}.mp3"
		subprocess.run([sys.executable, "-m", "edge_tts", f"--voice={name}", "--rate=+22%", "--pitch=+2Hz",
						f"--text={t}", f"--write-media={path}"], check=True, timeout=45,
					   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
		out.append((path, duration(ffmpeg, path)))
	return out


def music(seconds, path, bpm=100, sr=44100):
	"""Soft, upbeat news-style bed: kick, offbeat shaker, warm chords, plucked arpeggio."""
	import numpy as np
	n = int(seconds * sr) + sr
	t = np.arange(n) / sr
	beat = 60 / bpm
	out = np.zeros(n)
	chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
	hz = lambda m: 440 * 2 ** ((m - 69) / 12)
	bar = 4 * beat
	rng = np.random.default_rng(7)
	for b in range(int(seconds / bar) + 2):
		start = b * bar
		notes = chords[b % 4]
		i0, i1 = int(start * sr), min(int((start + bar) * sr), n)
		if i0 >= n:
			break
		tt = t[i0:i1] - start
		env = np.minimum(tt / 0.25, 1) * np.minimum((bar - tt) / 0.3, 1)
		pad = sum(np.sin(2 * math.pi * hz(m) * tt) + 0.3 * np.sin(4 * math.pi * hz(m) * tt) for m in notes)
		out[i0:i1] += 0.10 * env * pad
		out[i0:i1] += 0.16 * env * np.sin(2 * math.pi * hz(notes[0] - 12) * tt)
		for s8 in range(8):  # plucked arpeggio, eighth notes
			st = start + s8 * beat / 2
			j0 = int(st * sr)
			if j0 >= n:
				break
			j1 = min(j0 + int(0.4 * sr), n)
			ts = t[j0:j1] - st
			m = notes[(0, 1, 2, 1)[s8 % 4]] + 12
			out[j0:j1] += 0.09 * np.exp(-ts * 9) * np.sin(2 * math.pi * hz(m) * ts)
		for q in range(4):
			st = start + q * beat
			j0 = int(st * sr)
			if j0 >= n:
				break
			if q in (0, 2):  # soft kick
				j1 = min(j0 + int(0.3 * sr), n)
				ts = t[j0:j1] - st
				f = 50 + 70 * np.exp(-ts * 30)
				out[j0:j1] += 0.45 * np.exp(-ts * 12) * np.sin(2 * math.pi * np.cumsum(f) / sr)
			k0 = int((st + beat / 2) * sr)  # offbeat shaker
			k1 = min(k0 + int(0.06 * sr), n)
			if k0 < n:
				noise = rng.standard_normal(k1 - k0)
				noise = np.diff(noise, prepend=0)
				out[k0:k1] += 0.05 * np.exp(-(t[k0:k1] - t[k0]) * 60) * noise
	out = out[: int(seconds * sr)]
	fade = int(1.5 * sr)
	out[-fade:] *= np.linspace(1, 0, fade)
	out[: int(0.3 * sr)] *= np.linspace(0, 1, int(0.3 * sr))
	out = out / (np.abs(out).max() or 1) * 0.89
	pcm = (out * 32767).astype("<i2")
	with wave.open(str(path), "wb") as w:
		w.setnchannels(1)
		w.setsampwidth(2)
		w.setframerate(sr)
		w.writeframes(pcm.tobytes())
	return path
