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
# ليست قطاعات: المؤشر العام، ومؤشرات MSCI والأكبر 50، ونمو، والصكوك والسندات
NOT_SECTOR = {"TASI", "MT30", "MT30USD", "TT50CI", "NOMUC", "TCBI", "TGDI", "TSBI"}
import time
import tvDatafeed as tvd
tv = tvd.TvDatafeed()
rows = []
for s, desc in found.items():
    if s in NOT_SECTOR: continue
    d = None
    for _ in range(3):
        try:
            d = tv.get_hist(s, "TADAWUL", tvd.Interval.in_daily, n_bars=30)
            if d is not None and len(d) > 6: break
        except Exception: pass
        time.sleep(1)
    if d is None or len(d) < 6:
        rows.append({"sym": s, "description": desc, "error": "no bars"}); continue
    c = d["close"]
    # أداء الأسبوع = آخر 5 جلسات (أسبوع تداول السعودي)، كما في صفحات الأداء الجاهزة (أداء أسبوع)
    rows.append({"sym": s, "description": desc, "date": str(d.index[-1].date()), "close": round(float(c.iloc[-1]), 2),
                 "perfW": round((float(c.iloc[-1]) / float(c.iloc[-6]) - 1) * 100, 2),
                 "perf1M": round((float(c.iloc[-1]) / float(c.iloc[-22]) - 1) * 100, 2) if len(c) >= 22 else None})
    time.sleep(0.3)
rows.sort(key=lambda x: -(x["perfW"] if x.get("perfW") is not None else -1e9))
for i, x in enumerate([r for r in rows if r.get("perfW") is not None], 1): x["rank"] = i
json.dump({"computed": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "source": "مؤشرات قطاعات تداول الرسمية عبر TradingView",
           "definition": "perfW = تغيّر آخر 5 جلسات؛ rank 1 = أفضل قطاع هذا الأسبوع", "sectors": rows},
          open(os.path.join(ROOT, "data", "sa_sectors.json"), "w"), ensure_ascii=False, indent=1)
for x in rows: print(x.get("rank"), x["sym"], x["description"], x.get("perfW"))
