"""Wait for the close, then wait until Yahoo's closing numbers stop changing.
Since 7 Dec 2026: cash market 3:30, closing auction sets closing prices by 3:40, F&O trades till 3:45."""
import datetime as dt
import time

from .market_data import IST, MAIN_INDICES, day_stats, download, log


def at(day, h, m):
	return dt.datetime.combine(day, dt.time(h, m), IST)


def sleep_until_close(today, start=(15, 46)):
	"""Runs start early (GitHub can be late); sleep here until just after the close."""
	wake = at(today, *start)
	left = (wake - dt.datetime.now(IST)).total_seconds()
	if left > 0:
		log(f"Market band hone ka intezaar: {left / 60:.0f} min (till {wake:%H:%M})")
		time.sleep(left)


def wait_for_final(today, same=3, gap=60, give_up=(15, 57)):
	"""True once the 3 index closes read the same `same` times in a row, a minute apart.
	False if today's bar never shows up (holiday). Late runs (after 4:10 PM) skip the check."""
	readings = []
	deadline = max(at(today, *give_up), dt.datetime.now(IST) + dt.timedelta(minutes=10))
	while True:
		df = download(list(MAIN_INDICES.values()))
		stats = [day_stats(df, s, today) for s in MAIN_INDICES.values()]
		now = dt.datetime.now(IST)
		if all(stats):
			closes = tuple(round(s["close"], 2) for s in stats)
			readings.append(closes)
			log(f"Nifty / Sensex / Bank Nifty close: {closes}")
			if now >= at(today, 16, 10) or readings[-same:] == [closes] * same:
				return True
		else:
			log("Today's closing bar not on Yahoo yet")
		if now >= deadline:
			if readings:
				log("Numbers still moving at the deadline - using the latest ones")
			return bool(readings)
		time.sleep(gap)
