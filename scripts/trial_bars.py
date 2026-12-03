"""بيانات تجربة منهج أبو خالد (methodology/Trial_Protocol_v1.0.md) — قراءة فقط، بطلب المستخدم 2026-12-03.
المدخل: SYMBOLS = "NASDAQ:ANET,TADAWUL:6015,..." (يُضاف دائماً SP:SPX وTADAWUL:TASI وTVC:VIX).
المخرج: trial/bars/<EXCH>_<SYM>.csv (الأمريكي: US_<SYM>.csv أياً كانت بورصته) (آخر 300 شمعة يومية مع المتوسطات اليومية ومتوسطي 10 و30 أسبوعاً ومتوسطات الحجم)،
و trial/fund.json للأسهم الأمريكية (القطاع والصناعة والبيتا والمبيعات وموعد النتائج وبيانات الفحص الشرعي الاحتياطي)."""
import json, os, time, datetime as dt, requests
import tvDatafeed as tvd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "trial", "bars"); os.makedirs(OUT, exist_ok=True)
syms = [s.strip() for s in os.environ.get("SYMBOLS", "").split(",") if ":" in s]
for base in ("SP:SPX", "TADAWUL:TASI", "TVC:VIX"):
    if base not in syms: syms.append(base)
tv = tvd.TvDatafeed()
def hist(s, e, iv=tvd.Interval.in_daily, n=600):
    for _ in range(3):
        try:
            d = tv.get_hist(s, e, iv, n_bars=n)
            if d is not None and len(d) > 20: return d
        except Exception: pass
        time.sleep(1.5)
done, found = {}, {}
USX = ("NASDAQ", "NYSE", "AMEX")
for full in syms:
    ex, s = full.split(":", 1)
    d = hist(s, ex)
    if d is None and ex in USX:   # الرمز قد يكون في بورصة أمريكية أخرى
        for alt in USX:
            if alt != ex and (d := hist(s, alt)) is not None: ex = alt; break
    if d is None: done[full] = "no data"; continue
    if ex in USX: found[s] = ex
    d.index = d.index.normalize()
    c, v = d["close"], d["volume"]
    for k in (9, 20, 21, 50, 150, 200): d[f"sma{k}"] = c.rolling(k).mean()
    d["vol_avg20"], d["vol_avg50"] = v.rolling(20).mean(), v.rolling(50).mean()
    w = c.resample("W-FRI").last().dropna()
    for k in (10, 30):
        d[f"sma{k}w"] = w.rolling(k).mean().reindex(d.index, method="ffill")
    d = d.drop(columns=[x for x in ("symbol",) if x in d.columns]).tail(300).round(4)
    d.to_csv(os.path.join(OUT, f"{'US' if ex in USX else ex}_{s}.csv"), index_label="date"); done[full] = str(d.index[-1].date())
    time.sleep(0.3)
us = [f"{ex}:{s}" for s, ex in found.items()]
fund = {}
if us:
    FC = ["name", "sector", "industry", "beta_1_year", "market_cap_basic", "total_revenue_yoy_growth_fq", "earnings_release_next_date",
          "total_debt_fq", "cash_n_short_term_invest_fq", "close"]
    try:
        r = requests.post("https://scanner.tradingview.com/america/scan", json={"symbols": {"tickers": us}, "columns": FC}, timeout=60).json()
        for x in r.get("data", []):
            g = dict(zip(FC, x["d"]))
            if g.get("earnings_release_next_date"):
                g["earnings_release_next_date"] = dt.datetime.utcfromtimestamp(g["earnings_release_next_date"]).strftime("%Y-%m-%d")
            fund[x["s"]] = g
    except Exception as e:
        fund["_error"] = str(e)[:200]
json.dump({"computed": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "bars_last_date": done, "fund": fund},
          open(os.path.join(ROOT, "trial", "fund.json"), "w"), ensure_ascii=False, indent=1)
print(done)
