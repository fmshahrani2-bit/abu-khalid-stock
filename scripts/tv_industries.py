"""كتالوج صناعات TradingView للسوق الأمريكي (قراءة فقط) — FINVIZ Industry Mapping Engine، بطلب المستخدم 2026-12-03.
يكتب mapping/tv_industries.json: لكل صناعة قطاعها وعدد الأسهم وأمثلة بأكبر قيمة سوقية (لمراجعة المقابلة يدوياً).
لا يغيّر أي بيانات أخرى في المستودع."""
import json, os, datetime as dt, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLS = ["name", "description", "sector", "industry", "market_cap_basic"]
body = {"filter": [{"left": "type", "operation": "equal", "right": "stock"},
                   {"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]}],
        "columns": COLS, "sort": {"sortBy": "market_cap_basic", "sortOrder": "desc"}, "range": [0, 20000]}
r = requests.post("https://scanner.tradingview.com/america/scan", json=body, timeout=120); r.raise_for_status()
rows = [dict(zip(COLS, x["d"]), sym=x["s"]) for x in r.json().get("data", [])]
cat = {}
for x in rows:
    ind = x.get("industry")
    if not ind: continue
    c = cat.setdefault(ind, {"tv_sector": x.get("sector"), "n": 0, "examples": []})
    c["n"] += 1
    if len(c["examples"]) < 8: c["examples"].append(f'{x["name"]} ({x["description"][:40]})')
os.makedirs(os.path.join(ROOT, "mapping"), exist_ok=True)
json.dump({"computed": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "stocks": len(rows), "industries": dict(sorted(cat.items()))},
          open(os.path.join(ROOT, "mapping", "tv_industries.json"), "w"), ensure_ascii=False, indent=1)
print(len(rows), len(cat))
