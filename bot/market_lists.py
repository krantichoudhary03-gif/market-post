"""Which shares are in Nifty 50, Bank Nifty and Sensex today."""
import datetime as dt
import io
import re

import pandas as pd
import requests

NSE_LISTS = {
	"Nifty 50": ("https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv", 45),
	"Bank Nifty": ("https://www.niftyindices.com/IndexConstituent/ind_niftybanklist.csv", 10),
}

BROWSER = {
	"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
	"(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
	"Accept": "text/csv,text/plain,*/*",
}

SHORT_NAMES = {
	"TCS": "TCS", "HINDUNILVR": "HUL", "LT": "L&T", "SBIN": "SBI", "M&M": "Mahindra & Mahindra",
	"ETERNAL": "Eternal (Zomato)", "KOTAKBANK": "Kotak Bank", "BAJAJ-AUTO": "Bajaj Auto",
	"DRREDDY": "Dr Reddy's", "TMPV": "Tata Motors PV", "AUBANK": "AU Small Finance",
	"IDFCFIRSTB": "IDFC First Bank", "PNB": "PNB", "INDIGO": "IndiGo",
}

INDUSTRY_SHORT = {
	"Information Technology": "IT",
	"Fast Moving Consumer Goods": "FMCG",
	"Financial Services": "Financial",
	"Oil Gas & Consumable Fuels": "Oil & Gas",
	"Automobile and Auto Components": "Auto",
	"Automobile": "Auto",
	"Metals & Mining": "Metal",
	"Healthcare": "Pharma/Healthcare",
}



def log(msg):
	print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def clean_name(symbol, name):
	if symbol in SHORT_NAMES:
		return SHORT_NAMES[symbol]
	name = re.sub(r"\b(Limited|Ltd\.?|Corporation of India|Company)\b", "", str(name), flags=re.I)
	return re.sub(r"\s+", " ", name).strip(" .,")


def _rows(rows):
	return [{"symbol": s, "name": n, "industry": i} for s, n, i in rows]


def constituents(cfg, today):
	"""Return {index name: [ {symbol, name, industry} ]} and where each list came from."""
	out, source = {}, {}
	fallbacks = {"Nifty 50": cfg["nifty50_fallback"], "Bank Nifty": cfg["banknifty_fallback"]}
	for index, (url, min_count) in NSE_LISTS.items():
		try:
			r = requests.get(url, headers=BROWSER, timeout=20)
			r.raise_for_status()
			df = pd.read_csv(io.StringIO(r.text))
			df.columns = [c.strip().lower() for c in df.columns]
			rows = [
				{"symbol": str(s).strip(), "name": clean_name(str(s).strip(), n), "industry": str(i).strip()}
				for s, n, i in zip(df["symbol"], df["company name"], df["industry"])
			]
			if len(rows) >= min_count:
				out[index], source[index] = rows, "NSE live list"
				continue
			log(f"{index}: NSE list too short ({len(rows)}), using saved list")
		except Exception as e:  # site down / blocked
			log(f"{index}: NSE list not available ({e.__class__.__name__}), using saved list")
		out[index], source[index] = _rows(fallbacks[index]), "saved list"

	sensex = _rows(cfg["sensex"])
	for change in cfg.get("sensex_changes") or []:
		if today >= dt.date.fromisoformat(str(change["from"])):
			sensex = [r for r in sensex if r["symbol"] != change["remove"]]
			if not any(r["symbol"] == change["add"][0] for r in sensex):
				sensex += _rows([change["add"]])
	out["Sensex"], source["Sensex"] = sensex, "config list"
	return out, source
