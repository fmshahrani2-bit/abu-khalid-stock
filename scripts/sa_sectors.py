"""مؤشرات قطاعات تداول الرسمية — أداء الأسبوع (طريقة أبو خالد: "نذهب إلى أفضل قطاع خلال الأسبوع"، S24 03:38؛ S16 41:38–43:50).
بطلب المستخدم 2026-12-03 (البند 3). قراءة فقط: يبحث في TradingView عن مؤشرات بورصة TADAWUL، ثم يقرأ أداءها من الماسح.
المخرج: data/sa_sectors.json مرتباً بأداء الأسبوع، والأول هو الأفضل."""
import json, os, datetime as dt, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/", "User-Agent": "Mozilla/5.0"}
found = {}
for st in ("index", "indices", ""):
    try:
        u = "https://symbol-search.tradingview.com/symbol_search/v3/"
        r = requests.get(u, params={"text": "", "exchange": "TADAWUL", "search_type": st, "lang": "en", "domain": "production",
                                    "hl": 0, "start": 0}, headers=H, timeout=30)
        js = r.json(); items = js.get("symbols", js) if isinstance(js, dict) else js
        print("search", st, r.status_code, len(items))
        for x in items:
            if str(x.get("type", "")).lower() == "index" and x.get("exchange", "").upper().startswith("TADAWUL"):
                found[x["symbol"].replace("<em>", "").replace("</em>", "")] = x.get("description", "")
    except Exception as e:
        print("search err", st, e)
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
