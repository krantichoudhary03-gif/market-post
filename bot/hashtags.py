"""Picks the 5 hashtags for each post from that day's numbers (Instagram allows 5 per post)."""
import re

BASE = ["#ShareMarket", "#StockMarketIndia"]
INDEX_TAGS = {
	"Nifty 50": ["#Nifty50", "#NiftyToday"],
	"Sensex": ["#Sensex", "#SensexToday"],
	"Bank Nifty": ["#BankNifty", "#BankNiftyToday"],
}


def tag(name):
	"""'Tata Motors PV' -> '#TataMotorsPV', "Dr Reddy's" -> '#DrReddys'."""
	words = re.sub(r"[^A-Za-z0-9 ]", "", name.replace("&", " ")).split()
	return "#" + "".join(w if w.isupper() else w[:1].upper() + w[1:] for w in words)


def five(tags):
	out = []
	for t in tags:
		if t and len(t) > 2 and t.lower() not in [x.lower() for x in out]:
			out.append(t)
	return out[:5]


def overview(data):
	p = data["indices"]["Nifty 50"]["pct"]
	mood = "#MarketRally" if p >= 1 else "#MarketFall" if p <= -1 else "#StockMarketToday"
	return five(["#Nifty50", "#Sensex"] + BASE + [mood])


def index(data, name):
	stocks = data["boards"][name]["stocks"]
	mover = max(stocks, key=lambda x: abs(x["pct"]))["name"] if stocks else ""
	return five(INDEX_TAGS[name] + BASE + [tag(mover)])


def sectors(data):
	secs = data["sectors"]
	best, worst = (tag(secs[0]["name"]), tag(secs[-1]["name"])) if secs else ("", "")
	return five(["#SectorPerformance", best, worst] + BASE + ["#MarketUpdate"])


def fii(data):
	return five(["#FIIDII", "#FIIData"] + BASE + ["#Nifty50"])


def reel(data):
	return five(["#StockMarketToday", "#Nifty50", "#Sensex"] + BASE)
