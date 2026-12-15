"""Fetch NSE/BSE closing data and turn it into everything the slides need."""
import datetime as dt
import time
from zoneinfo import ZoneInfo

import pandas as pd
import yfinance as yf

from .market_lists import constituents

IST = ZoneInfo("Asia/Kolkata")

MAIN_INDICES = {"Nifty 50": "^NSEI", "Sensex": "^BSESN", "Bank Nifty": "^NSEBANK"}


def log(msg):
	print(f"[{dt.datetime.now(IST):%H:%M:%S}] {msg}", flush=True)


def today_ist():
	return dt.datetime.now(IST).date()


def yahoo_symbol(index, symbol):
	# NSE prices for every share: Yahoo's BSE (.BO) prices often arrive late or missing
	return f"{symbol}.NS"


def download(symbols):
	last_error = None
	for attempt in range(4):
		try:
			df = yf.download(
				sorted(set(symbols)), period="10d", interval="1d", group_by="ticker",
				auto_adjust=False, progress=False, threads=True,
			)
			if df is not None and not df.empty:
				return df
			last_error = "empty response"
		except Exception as e:
			last_error = e
		wait = 30 * (attempt + 1)
		log(f"Yahoo download failed ({last_error}); retry in {wait}s")
		time.sleep(wait)
	raise RuntimeError(f"Could not download prices from Yahoo Finance: {last_error}")


def day_stats(df, symbol, today):
	"""Close / prev close / change for one symbol, only if it has a bar for today."""
	try:
		d = df[symbol].dropna(subset=["Close"])
	except KeyError:
		return None
	d = d[[pd.Timestamp(i).date() <= today for i in d.index]]  # ignore days after the post date
	if len(d) < 2 or pd.Timestamp(d.index[-1]).date() != today:
		return None
	last, prev = d.iloc[-1], d.iloc[-2]
	close, prev_close = float(last["Close"]), float(prev["Close"])
	if prev_close <= 0:
		return None
	return {
		"close": close, "prev": prev_close, "chg": close - prev_close,
		"pct": (close - prev_close) / prev_close * 100,
		"open": float(last["Open"]), "high": float(last["High"]), "low": float(last["Low"]),
	}


def wait_for_today(today, tries=5, gap=300):
	"""Yahoo can take a few minutes after 3:30 PM. Returns False if market was closed today."""
	for i in range(tries):
		df = download(list(MAIN_INDICES.values()))
		if all(day_stats(df, s, today) for s in MAIN_INDICES.values()):
			return True
		if i < tries - 1:
			log(f"Today's closing bar not on Yahoo yet; checking again in {gap // 60} min")
			time.sleep(gap)
	return False


def build(cfg, today=None, wait=True):
	today = today or today_ist()
	if wait and not wait_for_today(today):
		return None  # holiday / no trading today

	lists, list_source = constituents(cfg, today)
	symbols = list(MAIN_INDICES.values()) + list(cfg["sectors"].values())
	for index, rows in lists.items():
		symbols += [yahoo_symbol(index, r["symbol"]) for r in rows]
	log(f"Downloading {len(set(symbols))} symbols from Yahoo Finance")
	df = download(symbols)

	indices = {}
	for name, sym in MAIN_INDICES.items():
		s = day_stats(df, sym, today)
		if not s:
			raise RuntimeError(f"No closing data for {name} today - not posting.")
		if abs(s["pct"]) > 15:
			raise RuntimeError(f"{name} moved {s['pct']:.1f}% - looks like bad data, not posting.")
		indices[name] = s

	boards = {}
	for index, rows in lists.items():
		stocks = []
		for r in rows:
			s = day_stats(df, yahoo_symbol(index, r["symbol"]), today)
			if s and abs(s["pct"]) < 25:
				stocks.append({**r, **s})
		missing = sorted({r["symbol"] for r in rows} - {x["symbol"] for x in stocks})
		if missing:
			log(f"{index}: no data for {', '.join(missing)}")
		if len(stocks) < 0.7 * len(rows):
			raise RuntimeError(f"Only {len(stocks)}/{len(rows)} {index} shares have data today - not posting.")
		stocks.sort(key=lambda x: x["pct"], reverse=True)
		boards[index] = {
			"stocks": stocks,
			"gainers": [x for x in stocks if x["pct"] > 0][:5],
			"losers": [x for x in reversed(stocks) if x["pct"] < 0][:5],
			"adv": sum(x["pct"] > 0 for x in stocks),
			"dec": sum(x["pct"] < 0 for x in stocks),
			"unch": sum(x["pct"] == 0 for x in stocks),
			"total": len(rows),
			"list_source": list_source[index],
		}

	sectors = []
	for name, sym in cfg["sectors"].items():
		s = day_stats(df, sym, today)
		if s:
			sectors.append({"name": name, **s})
		else:
			log(f"Sector {name} ({sym}) has no data today - skipped")
	sectors.sort(key=lambda x: x["pct"], reverse=True)

	return {"date": today, "indices": indices, "boards": boards, "sectors": sectors}
