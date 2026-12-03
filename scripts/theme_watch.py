"""Theme Recovery Watchlist — تحديث يومي (طلب المستخدم 2026-12-03). قائمة مراقبة فقط: لا إشارة شراء، ولا تأثير على nominate.py أو قواعد الدخول.
المخرجات في مجلد theme/ فقط: state.json (السجل والمراحل وتواريخها)، latest.json (الجدول والتنبيهات)، و<التاريخ>.json.
المعايير في scripts/theme_lib.py مع مصدر كل منها.
"""
import os, sys, json, time, datetime as dt, requests, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from theme_lib import indicators, stage_at, alerts, AR, DD_MIN, MCAP_PCT
import tvDatafeed as tvd

OUT = os.path.join(ROOT, "theme"); os.makedirs(OUT, exist_ok=True)
SP = os.path.join(OUT, "state.json")
state = json.load(open(SP)) if os.path.exists(SP) else {"us": {}, "sa": {}}
TODAY = dt.date.today().isoformat()
COLS = ["name", "description", "close", "market_cap_basic", "price_52_week_high", "sector", "exchange"]
MK = {"us": {"url": "https://scanner.tradingview.com/america/scan", "idx": ("SPX", "SP"),
             "flt": [{"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]}]},
      "sa": {"url": "https://scanner.tradingview.com/ksa/scan", "idx": ("TASI", "TADAWUL"),
             "flt": [{"left": "exchange", "operation": "equal", "right": "TADAWUL"}]}}
# الثيم: قائمة أبو خالد 11-20 (القروب 18756–18758): "ثيم الذكاء الاصطناعي والبنية التحتية والطاقة"
THEME = {}
try:
    for m in json.load(open(os.path.join(ROOT, "picks", "mentions.json"))):
        if "18752" in (m.get("source") or ""): THEME[m["sym"]] = "ثيم أبو خالد 11-20: ذكاء اصطناعي وبنية تحتية وطاقة"
except Exception: pass

key_in_theme = lambda k: k in THEME
tv = tvd.TvDatafeed()
def hist(sym, ex):
    for _ in range(3):
        try:
            d = tv.get_hist(sym, ex, tvd.Interval.in_daily, n_bars=320)
            if d is not None and len(d) > 220: return d
        except Exception: pass
        time.sleep(2)
    return None

report = {"date": TODAY, "note": "قائمة مراقبة فقط — لا إشارة شراء في أي مرحلة. المعايير استكشافية من المواصفات الملصقة، ليست قواعد منسوبة إلى أبو خالد.",
          "markets": {}}
for mk, c in MK.items():
    rows = requests.post(c["url"], json={"filter": [{"left": "type", "operation": "equal", "right": "stock"}] + c["flt"],
                                         "columns": COLS, "range": [0, 6000]}, timeout=60).json()["data"]
    rows = [dict(zip(COLS, r["d"]), sym=r["s"]) for r in rows]
    if mk == "sa": rows = [r for r in rows if str(r["name"])[:1] in "12345678" and len(str(r["name"])) == 4]
    mc = pd.Series({r["sym"]: r["market_cap_basic"] for r in rows if r["market_cap_basic"]})
    pct = mc.rank(pct=True) * 100
    info = {r["sym"]: r for r in rows}
    new = [s for s, r in info.items() if s in pct and pct[s] >= MCAP_PCT and r["close"] and r["price_52_week_high"]
           and (r["close"] / r["price_52_week_high"] - 1) * 100 <= DD_MIN]
    S = state.setdefault(mk, {})
    for s in new:
        key = s.split(":")[1]
        if key not in S: S[key] = {"full": s, "date_added": TODAY, "stage": None, "history": []}
    idf = hist(*c["idx"])
    if idf is not None: idf.index = idf.index.normalize()
    ir = idf.close.pct_change() if idf is not None else None
    table, al_all = [], []
    for key, e in S.items():
        ex = e["full"].split(":")[0]
        d = hist(key, ex)
        if d is None: e["last_error"] = TODAY; continue
        d.index = d.index.normalize()
        x = indicators(d[["open", "high", "low", "close", "volume"]])
        i = len(x) - 1
        if not e.get("seeded"):
            # تاريخ الاكتشاف = بداية فترة الهبوط الحالية (أول جلسة متصلة بالهبوط ≥ 30% حتى اليوم)، ليُحسب تقدم المراحل من أول يوم.
            # القيمة السوقية التاريخية غير متاحة هنا، فيُعتمد شرط الهبوط فقط للتأريخ (تعريف آلي معلن).
            ok = (x.dd <= DD_MIN).values; j = i
            while j > 0 and ok[j - 1]: j -= 1
            if ok[i]: e["date_added"] = str(x.index[j].date())
            e["seeded"] = True
        added = pd.Timestamp(e["date_added"])
        i0 = min(i, max(0, x.index.searchsorted(added)))
        st = stage_at(x, i, i0)
        a = alerts(x, i, e.get("stage"), st, mk)
        if st != e.get("stage"): e["history"].append({"date": TODAY, "stage": st})
        e["stage"] = st; e["last_update"] = TODAY
        beta = None
        if ir is not None:
            r = x.close.pct_change(); t = ir.reindex(x.index)
            beta = r.iloc[-250:].cov(t.iloc[-250:]) / t.iloc[-250:].var()
        rw = x.iloc[-1]; inf = info.get(e["full"], {})
        row = {"symbol": key, "company": inf.get("description"), "market_cap": inf.get("market_cap_basic"),
               "mcap_pct": round(float(pct.get(e["full"], float("nan"))), 0) if e["full"] in pct else None,
               "sector": inf.get("sector"), "theme": THEME.get(key, inf.get("sector")),
               "drawdown_pct": round(float(rw.dd), 1), "from_52w_high_pct": round(float(rw.dd), 1),
               "close": round(float(rw.close), 2),
               **{f"sma{n}": round(float(rw[f"sma{n}"]), 2) for n in (50, 100, 150, 200)},
               **{f"vs_sma{n}_pct": round(float((rw.close / rw[f"sma{n}"] - 1) * 100), 1) for n in (50, 100, 150, 200)},
               "volume": int(rw.volume), "history": e["history"],
               "relvol20": round(float(rw.relvol20), 2), "beta": round(float(beta), 2) if beta == beta and beta is not None else None,
               "stage": st, "stage_ar": AR[st], "date_added": e["date_added"], "last_update": TODAY,
               "stage_since": (e["history"][-1]["date"] if e["history"] else TODAY), "alerts": a, "buy_signal": False}
        table.append(row)
        if a: al_all.append({"symbol": key, "alerts": a})
    order = {k: n for n, k in enumerate(["Ready for Review", "Recovery Evidence", "Base Formation", "Monitoring", "Discovered"])}
    table.sort(key=lambda r: (order[r["stage"]], -(r["market_cap"] or 0)))
    report["markets"][mk] = {"count": len(table), "by_stage": {AR[k]: sum(r["stage"] == k for r in table) for k in order}, "alerts": al_all, "table": table}
    print(mk, len(table), report["markets"][mk]["by_stage"], "alerts", len(al_all))

json.dump(state, open(SP, "w"), ensure_ascii=False, indent=1)
# ملف مسطح لمنصة الأسهم (تبويب مراقبة الثيم): صف لكل سهم، السوقان معاً
MN = {"us": "الأمريكي", "sa": "السعودي"}
flat = []
for mk, v in report["markets"].items():
    for r in v["table"]:
        flat.append({"market": MN[mk], "symbol": r["symbol"], "company": r["company"], "sector": r["sector"], "theme": r["theme"],
                     "inLecturerList": key_in_theme(r["symbol"]) if mk == "us" else False,
                     "marketCap": r["market_cap"], "drawdown": r["drawdown_pct"], "beta": r["beta"], "close": r["close"],
                     "sma30w": r["sma150"], "vsSma30w": r["vs_sma150_pct"], "sma50": r["sma50"], "vsSma50": r["vs_sma50_pct"],
                     "sma100": r["sma100"], "sma200": r["sma200"], "vsSma200": r["vs_sma200_pct"], "volume": r["volume"], "relVol20": r["relvol20"],
                     "stage": r["stage"], "stageAr": r["stage_ar"], "dateAdded": r["date_added"], "stageSince": r["stage_since"],
                     "lastUpdate": r["last_update"], "alerts": " · ".join(r["alerts"]),
                     "history": " ← ".join(f'{h["date"]}: {AR.get(h["stage"], h["stage"])}' for h in r["history"])})
json.dump(flat, open(os.path.join(OUT, "platform.json"), "w"), ensure_ascii=False, indent=1)
for f in ("latest.json", f"{TODAY}.json"):
    json.dump(report, open(os.path.join(OUT, f), "w"), ensure_ascii=False, indent=1)
