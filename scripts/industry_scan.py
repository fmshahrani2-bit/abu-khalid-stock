"""أسهم صناعة بعينها من TradingView مع بيانات شروط الاختيار — لتطبيق طريقة أبو خالد (أفضل قطاع ← أفضل صناعة ← أسهمها؛ S16 41:38–43:50، S24).
بطلب المستخدم 2026-12-03 ("طبق طريقة ابو خالد"). قراءة فقط؛ الصناعات تُمرَّر في INDUSTRIES مفصولة بـ |.
المخرج: mapping/industry_scan.json (حقائق فقط، بلا ترتيب)."""
import json, os, time, datetime as dt, requests
import tvDatafeed as tvd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDS = [x.strip() for x in os.environ.get("INDUSTRIES", "Computer Peripherals").split("|") if x.strip()]
FC = ["name", "description", "industry", "sector", "exchange", "close", "beta_1_year", "market_cap_basic", "total_revenue_yoy_growth_fq",
      "earnings_per_share_diluted_yoy_growth_fq", "gross_margin_ttm", "average_volume_30d_calc", "earnings_release_next_date", "Perf.W"]
body = {"filter": [{"left": "type", "operation": "equal", "right": "stock"},
                   {"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]},
                   {"left": "industry", "operation": "in_range", "right": INDS}], "columns": FC, "range": [0, 500]}
rows = [dict(zip(FC, x["d"])) for x in requests.post("https://scanner.tradingview.com/america/scan", json=body, timeout=60).json().get("data", [])]
tv = tvd.TvDatafeed()
def hist(s, e):
    for _ in range(2):
        try:
            d = tv.get_hist(s, e, tvd.Interval.in_daily, n_bars=400)
            if d is not None and len(d) > 30: return d
        except Exception: pass
        time.sleep(1)
r2 = lambda x: None if x is None else round(float(x), 2)
idx = hist("SPX", "SP"); ic = idx["close"]
pf = lambda c, k: (c.iloc[-1] / c.iloc[-1 - k] - 1) * 100 if len(c) > k else None
out = {"computed": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "industries": INDS, "index_date": str(idx.index[-1].date()),
       "idx": {"perf1m": r2(pf(ic, 21)), "perf3m": r2(pf(ic, 63)), "dd3m": r2((ic.iloc[-1] / idx["high"].iloc[-63:].max() - 1) * 100),
               "above50": bool(ic.iloc[-1] > ic.rolling(50).mean().iloc[-1])}, "stocks": []}
for g in rows:
    rec = {"sym": g["name"], "name": g["description"], "industry": g["industry"], "beta": r2(g["beta_1_year"]), "mcap": g["market_cap_basic"],
           "salesG_q": r2(g["total_revenue_yoy_growth_fq"]), "epsG_q": r2(g["earnings_per_share_diluted_yoy_growth_fq"]), "gm": r2(g["gross_margin_ttm"]),
           "avgvol30": g["average_volume_30d_calc"], "perfW": r2(g["Perf.W"]),
           "next_results": dt.datetime.utcfromtimestamp(g["earnings_release_next_date"]).strftime("%Y-%m-%d") if g["earnings_release_next_date"] else None}
    d = hist(g["name"], g["exchange"])
    if d is None: rec["error"] = "no bars"; out["stocks"].append(rec); continue
    c, h = d["close"], d["high"]; ma = {k: c.rolling(k).mean() for k in (9, 20, 21, 50, 150, 200)}
    v = lambda s, i=-1: None if len(s) < abs(i) or s.iloc[i] != s.iloc[i] else float(s.iloc[i])
    x = float(c.iloc[-1])
    rec.update({"date": str(d.index[-1].date()), "bars": len(d), "close": r2(x), **{f"sma{k}": r2(v(ma[k])) for k in ma},
                "sma150_20ago": r2(v(ma[150], -21)), "perf1m": r2(pf(c, 21)), "perf3m": r2(pf(c, 63)),
                "from52h": r2((x / h.iloc[-252:].max() - 1) * 100), "dd3m": r2((x / h.iloc[-63:].max() - 1) * 100)})
    out["stocks"].append(rec); time.sleep(0.3)
json.dump(out, open(os.path.join(ROOT, "mapping", "industry_scan.json"), "w"), ensure_ascii=False, indent=1)
print(len(out["stocks"]))
