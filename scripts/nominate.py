"""ترشيح أسهم للمتابعة على طريقة أبو خالد — بطلب المستخدم 2026-11-18 ("ابغى تقوم انت بدل ابو خالد وترشح").
المنطق مأخوذ من أنماط اختياراته الفعلية (picks/features.json وLecturer_Selection_Policy.md)، وهو [استنتاج غير مؤكد] لا قاعدة صريحة:
  1. فلترة الكورس: عائد سنة > 20%، فوق متوسط 30 أسبوعاً و200 يوم (المرحلة الثانية). الأمريكي: سعر ≥ 10، سيولة > 200 ألف.
  2. أقوى من المؤشر شهراً وثلاثة أشهر (أوضح سمة في اختياراته: 50 من 56).
  3. (أُلغي 2026-12-02 بقرار المستخدم "لا تضيف شي من عندك": حد 12% من القمة رقم من المساعد لا من الكورس، وكان يُسقط ثلث اختياراته. القرب من القمة يُعرض فقط، S26 47:00.)
  4. قرار المستخدم 2026-12-04 ("يلغى اي شي لا يذكره ابو خالد"): أُلغي كل ما ليس من كلامه:
     حد السعر ≥ 10$، وحد أول 15، وترتيب القطاع بوسيط TradingView، و"القبلة" مفتاحاً للترتيب وهامش 2% في تعريفها،
     ووسم "قرب قمة السنة" (3%)، ووسم المالية بحد 15%، وقسم محفزات الشركات الكبرى (300 مليار، 7 أيام).
     تُعرض كل الأسهم المجتازة. "القبلة" معلومة فقط: لمس المتوسط فعلاً (القاع عنده أو تحته) والإغلاق فوقه.
  المالية: شروطه الثلاثة الربعية كما قالها (S16): المبيعات ≥ 25% لا يتنازل عنها، والربحية ≥ 25% والهامش الموجب يتنازل عنهما — تُعرض لا تُحذف.
هذا ترشيح للمتابعة فقط. الدخول تحكمه قواعد الكورس في البطاقات اليومية."""
import json, os, datetime as dt, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "nominate")
os.makedirs(OUT, exist_ok=True)
COLS = ["name", "description", "close", "low", "Perf.W", "Perf.1M", "Perf.3M", "Perf.Y", "SMA20", "SMA50", "SMA200", "SMA30|1W",
        "price_52_week_high", "volume", "average_volume_30d_calc", "total_revenue_yoy_growth_fq",
        "earnings_per_share_diluted_yoy_growth_fq", "gross_margin_ttm", "sector", "earnings_release_next_date", "market_cap_basic",
        # أعمدة جدول أبو خالد (صور القناة 2905–2906، استُخرجت بالمطابقة، S78): توقعات المحللين
        "earnings_per_share_forecast_next_fy", "revenue_forecast_next_fy", "net_income_estimate_ntm", "free_cash_flow_estimate_ntm",
        "price_earnings_fwd", "enterprise_value_ebitda_fwd", "price_sales_fwd", "total_debt_estimate_fy", "total_revenue_ttm"]
MK = {
    "sa": {"url": "https://scanner.tradingview.com/ksa/scan", "idx": "TADAWUL:TASI", "flt": []},
    "us": {"url": "https://scanner.tradingview.com/america/scan", "idx": "SP:SPX",
           "flt": [{"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]},
                   {"left": "average_volume_30d_calc", "operation": "greater", "right": 200000}]},
}
TODAY = dt.date.today().isoformat()

def scan(url, body):
    r = requests.post(url, json=body, timeout=60); r.raise_for_status()
    return [dict(zip(COLS, x["d"]), sym=x["s"]) for x in r.json().get("data", [])]

def r1(x): return None if x is None else round(float(x), 1)

result = {"date": TODAY, "note": "ترشيح للمتابعة على نمط اختيارات أبو خالد [استنتاج غير مؤكد]؛ ليس توصية ولا نقطة دخول", "markets": {}}
for m, c in MK.items():
    idx = scan(c["url"], {"symbols": {"tickers": [c["idx"]]}, "columns": COLS})[0]
    rows = scan(c["url"], {"filter": [{"left": "type", "operation": "equal", "right": "stock"},
                                      {"left": "Perf.Y", "operation": "greater", "right": 20}] + c["flt"],
                           "columns": COLS, "range": [0, 4000]})
    picks = []
    for x in rows:
        try:
            if not (x["close"] > x["SMA30|1W"] and x["close"] > x["SMA200"]): continue
            rs1, rs3 = x["Perf.1M"] - idx["Perf.1M"], x["Perf.3M"] - idx["Perf.3M"]
            if rs1 <= 0 or rs3 <= 0: continue
            fh = (x["close"] / x["price_52_week_high"] - 1) * 100
        except (TypeError, ZeroDivisionError):
            continue
        if m == "sa" and x["sym"].split(":")[1].startswith("9"): continue   # نمو (السوق الموازية): أبو خالد يختار من السوق الرئيسية
        k20 = x["low"] <= x["SMA20"] < x["close"]   # لمس فعلي بلا هامش (قرار 2026-12-04)
        k50 = x["low"] <= x["SMA50"] < x["close"]
        why = []
        if k50: why.append("قبلة متوسط 50 (معلومة)")
        elif k20: why.append("قبلة متوسط 20 (معلومة)")
        why.append(f"أقوى من المؤشر (+{rs1:.0f} شهر، +{rs3:.0f} ثلاثة أشهر)")
        sg, eg, gm = x["total_revenue_yoy_growth_fq"], x["earnings_per_share_diluted_yoy_growth_fq"], x["gross_margin_ttm"]
        # شروطه الثلاثة (S16 14:52–15:53): تُعرض كما هي بلا تصنيف من المساعد
        fin = "، ".join([("المبيعات ≥ 25% ✓" if (sg is not None and sg >= 25) else ("المبيعات < 25%" if sg is not None else "المبيعات غير متوفرة")),
                         ("الربحية ≥ 25% ✓" if (eg is not None and eg >= 25) else ("الربحية < 25%" if eg is not None else "الربحية غير متوفرة")),
                         ("الهامش موجب ✓" if (gm is not None and gm > 0) else ("الهامش غير موجب" if gm is not None else "الهامش غير متوفر"))])
        er = x["earnings_release_next_date"]
        picks.append({"sym": x["sym"].split(":")[1], "ex": x["sym"].split(":")[0], "name": x["description"], "sector": x["sector"], "close": x["close"],
                      "rs1m": r1(rs1), "rs3m": r1(rs3), "from52h": r1(fh), "kiss": k20 or k50,
                      "salesG": r1(sg), "epsG": r1(eg), "gm": r1(gm), "fin": fin,
                      "next_results": dt.datetime.utcfromtimestamp(er).strftime("%Y-%m-%d") if er else None,
                      "fwd": {"mcap": x["market_cap_basic"], "eps_fy_next": r1(x["earnings_per_share_forecast_next_fy"]),
                              "rev_fy_next": x["revenue_forecast_next_fy"], "rev_fwd_growth": r1((x["revenue_forecast_next_fy"] / x["total_revenue_ttm"] - 1) * 100) if x["revenue_forecast_next_fy"] and x["total_revenue_ttm"] else None,
                              "ni_ntm": x["net_income_estimate_ntm"], "fcf_ntm": x["free_cash_flow_estimate_ntm"], "pe_fwd": r1(x["price_earnings_fwd"]),
                              "ev_ebitda_fwd": r1(x["enterprise_value_ebitda_fwd"]), "ps_fwd": r1(x["price_sales_fwd"]), "debt_fy": x["total_debt_estimate_fy"]},
                      "why": "، ".join(why)})
    # ترتيب القطاع بوسيط TradingView أُلغي (قرار 2026-12-04): طريقته صفحة FINVIZ، وتأتي من البطاقة الأمريكية وdata/sa_sectors.json.
    picks.sort(key=lambda p: p["sym"])   # بلا ترتيب من المساعد (قرار 2026-12-04 "ثبت كلام ابو خالد فقط"): ترتيبه هو أفضل قطاع ثم صناعة من FINVIZ ثم الأقل تصحيحاً (S36)، ولا يتوفر هنا
    result["markets"][m] = {"index": {"close": idx["close"], "above50": idx["close"] > idx["SMA50"]},
                            "passed": len(picks), "top": picks}   # كل المجتازين بلا حد عددي

# --- النسخة 2 (المرحلتان 2–4 من مقترح 2026-12-04، "اعمل على ماتفقنا عليه"): القطاع ثم الصناعة من FINVIZ كما يفعل هو (S16 41:38، S24 03:38).
# المصدر: us/card.json (حقول FINVIZ تقرؤها مهمة الجهاز في المتصفح، وتنسخها مهمة التجربة إلى المستودع). لا جدول مقابلة ولا حساب من المساعد.
# لكل سهم حالة: متاح / القطاع فقط / غير متاح، ولا يُستبعد سهم لنقص البيانات.
try:
    CARD = json.load(open(os.path.join(ROOT, "us", "card.json"), encoding="utf-8"))
except Exception:
    CARD = {"date": None, "rows": []}
FV = {r["sym"]: r for r in CARD.get("rows", []) if r.get("fv_sector") or r.get("fv_industry")}
for m in result["markets"]:
    for p in result["markets"][m]["top"]:
        f = FV.get(p["sym"]) if m == "us" else None
        if f and f.get("fv_industry"):
            p["fv_status"] = "متاح"
        elif f and f.get("fv_sector"):
            p["fv_status"] = "القطاع فقط"
        else:
            p["fv_status"] = "غير متاح" if m == "us" else "غير متاح (قطاع تداول الرسمي لا يُقرأ هنا)"
        for k in ("fv_sector", "fv_sector_rank", "fv_industry", "fv_industry_rank"):
            p[k] = f.get(k) if f else None
us_top = result["markets"]["us"]["top"]
# أفضل قطاع هذا الأسبوع ثم أفضل صناعة فيه أولاً (تسلسله)، والباقي كما هو (أبجدي) بلا ترتيب من المساعد
best = [p for p in us_top if p.get("fv_sector_rank") == 1]
best.sort(key=lambda p: (p.get("fv_industry_rank") is None, p.get("fv_industry_rank") or 0, p["sym"]))
rest = [p for p in us_top if p.get("fv_sector_rank") != 1]
result["markets"]["us"]["top"] = best + rest
result["markets"]["us"]["finviz"] = {"card_date": CARD.get("date"), "best_sector": best[0]["fv_sector"] if best else None,
                                     "in_best_sector": len(best),
                                     "status_counts": {s: sum(p["fv_status"] == s for p in us_top) for s in ("متاح", "القطاع فقط", "غير متاح")}}
result["version"] = 2
result["measure_start"] = "2026-12-05"   # بدء قياس التقاط الأذكار الجديدة بالنسخة 2؛ النسخة 1 في nominate_v1/ للمقارنة

# --- فحص العين (S80، بطلب المستخدم 2026-11-18 "ابغى انت تتعود"): تقريب رقمي لنظرات الكورس على الشارت اليومي.
# كل بند مأخوذ من نص في الدروس؛ الحدود الرقمية هنا اختيار آلي للتقريب (الكورس يقول "بالنظر") ومعلنة.
def eye(sym_full, idx_df):
    import tvDatafeed as tvd
    ex, s = sym_full.split(":")
    d = _TV.get_hist(s, ex, tvd.Interval.in_daily, n_bars=260)
    if d is None:
        import time; time.sleep(2); d = _TV.get_hist(s, ex, tvd.Interval.in_daily, n_bars=260)
    if d is None or len(d) < 210: return {"note": "بيانات غير كافية"}
    c, h, l, v = d["close"], d["high"], d["low"], d["volume"]
    ma = {k: c.rolling(k).mean() for k in (9, 21, 50, 200)}
    order = bool(ma[9].iloc[-1] > ma[21].iloc[-1] > ma[50].iloc[-1] > ma[200].iloc[-1])  # الترتيب المثالي (S31 08:47)
    gap = (ma[9].iloc[-1] / ma[50].iloc[-1] - 1) * 100                                 # الفجوة بين المتوسطات (S31 12:01) — رقم للعرض فقط
    ext = (c.iloc[-1] / ma[9].iloc[-1] - 1) * 100                                      # فجوة السعر مع المتوسط الصغير (S31 14:44)
    # قرار المستخدم 2026-12-03 ("اي شي لم يذكر أبو خالد رقمه نرجع لمقاطع الفيديو"): حُذفت من الدرجة النظرات التي كانت
    # تُحسب بنوافذ من المساعد لا من الكورس: زاوية المتوسطات (5 أيام)، والقيعان الصاعدة والمؤشر يهبط (k=3 على 90 جلسة)،
    # والقاع قبل قاع المؤشر (60 جلسة)، وحجم الصعود مقابل النزول (20 جلسة)، والهدوء (10 مقابل 50).
    # نصّه: "لا نحكم الا عندما نشاهد" (S26 49:29)، و"لا يوجد exact science… يرجع إلى نظرتك إلى السابق… أهم مقياس هو النظر" (S31 24:16).
    # هذه النظرات تُقرأ بالعين في سجل العين (مهمة تحليل أسهم أبو خالد، الخطوة 9).
    checks = {"ترتيب 9>21>50>200": order,
              "غير ممتد عن متوسط 9 (< 7%)": ext < 7}  # رقم المحاضر: "7 إلى 8% مع كل صعود عن متوسط 9" (S34)
    by_eye = ["زاوية المتوسطات", "قيعان صاعدة والمؤشر يهبط", "قاعه قبل قاع المؤشر", "حجم الصعود > حجم النزول", "هدوء التذبذب"]
    checks = {k: bool(b) for k, b in checks.items()}
    return {"score": sum(checks.values()), "of": len(checks), "checks": checks,
            "gap_9_50": r1(gap), "ext_9": r1(ext), "by_eye": by_eye, "note": "نظرتان آليتان فقط (الترتيب، والامتداد عن متوسط 9 برقم المحاضر)؛ بقية نظرات العين (S80) بالنظر"}

try:
    import tvDatafeed as tvd
    _TV = tvd.TvDatafeed()
    for m, c in MK.items():
        ie, isy = c["idx"].split(":")
        try: idf = _TV.get_hist(isy, ie, tvd.Interval.in_daily, n_bars=260)
        except Exception: idf = None
        for p in result["markets"][m]["top"]:
            for f in [f"{p['ex']}:{p['sym']}"] + ([] if m == "sa" else [f"{e}:{p['sym']}" for e in ("NASDAQ", "NYSE", "AMEX") if e != p["ex"]]):
                try:
                    e = eye(f, idf)
                    if "score" in e: p["eye"] = e; break
                except Exception: pass
            p.setdefault("eye", {"note": "تعذر جلب الشارت"})
        # قرار حسب الكورس (S31 12:01–12:45، 26:20: "كلما زادت المسافة بين المتوسطات… خطير، فرصة الدخول ضئيلة… لا، تنتظر"؛
        # والقناة 1719: "أسهم ابتعدت كثيراً… يجب أن تبحث عن محطة دخول جديدة"): الممتد لا يُحذف من المتابعة، يُؤخَّر ويُوسم.
        for p in result["markets"][m]["top"]:
            ch = p["eye"].get("checks", {})
            p["state"] = "قريب من متوسطاته" if ch.get("غير ممتد عن متوسط 9 (< 7%)") else "قوي لكن ممتد — ينتظر قاعدة جديدة"  # حد الامتداد من S34
except Exception as ex:
    print("eye err", ex)

result["catalysts"] = []   # أُلغي قسم محفزات الشركات الكبرى (300 مليار، 7 أيام: أرقام المساعد) بقرار 2026-12-04؛ موعد نتائج كل سهم يبقى في next_results (S16 30:15)

json.dump(result, open(os.path.join(OUT, f"{TODAY}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(result, open(os.path.join(OUT, "latest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for m, v in result["markets"].items():
    print(m, "passed", v["passed"]); [print(" ", p["sym"], p.get("eye", {}).get("score"), {k: int(b) for k, b in p.get("eye", {}).get("checks", {}).items()}, "|", p["why"], "|", p["fin"]) for p in v["top"]]

