"""مؤشرات قطاعات تداول الرسمية — أداء الأسبوع (طريقة أبو خالد: "نذهب إلى أفضل قطاع خلال الأسبوع"، S24 03:38؛ S16 41:38–43:50).
بطلب المستخدم 2026-12-03 (البند 3). قراءة فقط: يبحث في TradingView عن مؤشرات بورصة TADAWUL، ثم يقرأ أداءها من الماسح.
المخرج: data/sa_sectors.json مرتباً بأداء الأسبوع، والأول هو الأفضل."""
import json, os, datetime as dt, requests
import tvDatafeed as tvd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tv = tvd.TvDatafeed()
found = {}
for q in ["TADAWUL", "Tadawul index", "sector index", "TASI", "Saudi", "Banks", "Energy", "Materials", "Insurance", "Real Estate",
          "Telecommunication", "Utilities", "Transportation", "Health Care", "Media", "Retailing", "Food", "Capital Goods",
          "Consumer", "Software", "Pharma", "REITs", "Diversified Financials", "Commercial"]:
    try:
        for x in tv.search_symbol(q, "TADAWUL") or []:
            if str(x.get("type", "")).lower() == "index":
                found[x["symbol"]] = x.get("description", "")
    except Exception as e:
        print("search err", q, e)
print(found)
COLS = ["name", "description", "close", "change", "Perf.W", "Perf.1M"]
tick = [f"TADAWUL:{s.replace('<em>','').replace('</em>','')}" for s in found]
rows = []
if tick:
    r = requests.post("https://scanner.tradingview.com/ksa/scan", json={"symbols": {"tickers": tick}, "columns": COLS}, timeout=60).json()
    rows = [dict(zip(COLS, x["d"]), sym=x["s"]) for x in r.get("data", [])]
rows.sort(key=lambda x: -(x["Perf.W"] if x.get("Perf.W") is not None else -1e9))
json.dump({"computed": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "found": found, "indices": rows},
          open(os.path.join(ROOT, "data", "sa_sectors.json"), "w"), ensure_ascii=False, indent=1)
for x in rows: print(x["sym"], x["description"], x.get("Perf.W"))
