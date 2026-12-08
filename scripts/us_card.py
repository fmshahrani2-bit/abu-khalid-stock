"""البطاقة الأمريكية السحابية الآلية (المرحلة الأولى للتحويل السحابي، طلب المستخدم 2026-12-08:
"تطوير البطاقة الأمريكية السحابية لتتعامل مع جميع الأسهم آلياً، دون قراءة يدوية، مع الحفاظ حرفياً على منهج أبو خالد وقواعد الاختيار").

تنقل خطوات مهمة "الأمريكي اليومي" (نصها الحي) كما هي، بلا متصفح:
- الخطوة 2 (الفلترة) حرفياً: سهم، NYSE/NASDAQ/AMEX، عائد سنة > 20، متوسط حجم 30 يوماً > 200 ألف، سعر ≥ 10؛
  الأساس = فوق متوسط 30 أسبوعاً وفوق متوسط 200 ونمو المبيعات ≥ 25؛ مرشح = الأساس + فوق متوسط 20 + أداء شهر و3 أشهر أعلى من S&P 500.
  أسهم "ذكره المحاضر" من البطاقة السابقة تبقى دائماً. حقول FINVIZ فارغة (لا تُقرأ في السحابة)، فالترتيب بأداء 3 أشهر كما تقول المهمة عند تعذّر FINVIZ.
- الخطوة 4 (المستويات والشكل والمقاومة والحالة) بقواعدها: الشكل VCP / شيك أوت / لا شكل؛ نقطة الدخول قمة القاعدة + هامش 0.4% (مثال المحاضر 12.60→12.65)؛
  الوقف تحت آخر انكماش أو تحت ذيل الشيك أوت؛ "لا شكل" = مستويات مراقبة فقط وتبقى السابقة ما لم يُكسر الوقف؛ المقاومة أدنى منطقة متعددة اللمسات فوق نقطة الدخول
  من الشهري ثم الأسبوعي ثم اليومي على الذيول، وإن لم توجد فلا مقاومة (قمة تاريخية)؛ cond_stop ≤ 8؛ cond_rr ≥ 3 أو بلا مقاومة؛ لا مطاردة فوق 3%؛
  cond_trigger = فوق الدخول وفوق قمة أمس وبلا مطاردة وبشكل من الكورس؛ الحالة "تحقق شرط الدخول" فقط إذا تحققت الأربعة.

اختيارات آلية ليست من الكورس (معلنة، لأن المهمة تقول "بالعين" هنا):
- الشكل من الكاشف الآلي scripts/vcp.py (المعتمد سابقاً، يُقارن بالعين يومياً في ملفات compare).
- منطقة المقاومة: قمم محورية (شمعتان على كل جانب) ضمن 1% من بعضها = منطقة واحدة (ALIGN_TOL في vcp.py)، وتُعد متعددة اللمسات من لمستين.
- "اقتراب": الإغلاق تحت نقطة الدخول بفارق 2% أو أقل (الرقم الإرشادي "2% from trigger" في نص المهمة السعودية، قرار المستخدم 2026-11-14).
- "لا شكل" لسهم جديد: قمة النطاق = أعلى قمة في آخر 20 جلسة + 0.01، والوقف = آخر قاع محوري تحت الإغلاق − 0.01.
- المستبعد (سعر شبه متجمد/استحواذ) لا يُحدَّد آلياً: يبقى قرار العين في مراجعة Claude.
تُعلَّم needs_eye=true لتراجعها مهمة Claude بالعين قبل أي اعتماد: الصفوف القريبة من الدخول (اقتراب / تحقق / ضمن 2% تحته أو 3% فوقه)، وكل صف رأت فيه العين السابقة VCP أو شيك أوت ولم يره الكاشف.

المخرج: cards_us/<التاريخ>.json (التاريخ = يوم التشغيل بتوقيت الرياض، كتسمية بطاقة اللابتوب) وcards_us/<التاريخ>_meta.json.
الاستعمال: python scripts/us_card.py [YYYY-MM-DD]
"""
import datetime as dt, json, os, sys, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcp import detect, ALIGN_TOL

SCAN = "https://scanner.tradingview.com/america/scan"
COLS = ["name", "description", "exchange", "close", "change", "high", "Perf.1M", "Perf.3M", "Perf.Y", "SMA20", "SMA50", "SMA200",
        "SMA10|1W", "SMA30|1W", "price_52_week_high", "High.All", "total_revenue_yoy_growth_fq",
        "earnings_per_share_diluted_yoy_growth_fq", "sector", "earnings_release_next_date"]
MARGIN = 1.004        # مثال المحاضر 12.60 → 12.65
NEAR = 0.02           # "2% from trigger" (إرشادي، نص المهمة السعودية)
MIN_TOUCH = 2


def post(body):
    for i in range(3):
        try:
            r = requests.post(SCAN, json=body, timeout=60); r.raise_for_status(); return r.json()
        except Exception:
            if i == 2: raise
            time.sleep(3)


def gt(a, b):
    return a is not None and b is not None and a > b


def screen():
    flt = [{"left": "type", "operation": "equal", "right": "stock"},
           {"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]},
           {"left": "Perf.Y", "operation": "greater", "right": 20},
           {"left": "average_volume_30d_calc", "operation": "greater", "right": 200000},
           {"left": "close", "operation": "egreater", "right": 10}]
    rows = [dict(zip(COLS, x["d"])) for x in post({"filter": flt, "options": {"lang": "en"}, "markets": ["america"], "columns": COLS, "range": [0, 3000]})["data"]]
    spx = dict(zip(COLS, post({"symbols": {"tickers": ["SP:SPX"]}, "columns": COLS})["data"][0]["d"]))
    return rows, spx


def extra_rows(syms):
    if not syms: return []
    d = post({"filter": [{"left": "name", "operation": "in_range", "right": sorted(syms)},
                         {"left": "type", "operation": "in_range", "right": ["stock", "fund", "dr"]}],
              "options": {"lang": "en"}, "markets": ["america"], "columns": COLS, "range": [0, 500]})["data"]
    return [dict(zip(COLS, x["d"])) for x in d]


def bars(tv, tvd, sym, ex, iv, n):
    for _ in range(3):
        try:
            d = tv.get_hist(sym, ex, iv, n_bars=n)
            if d is not None and len(d) > 5: return d
        except Exception:
            pass
        time.sleep(1.0)
    return None


def pivots_high(h, k=2):
    return [i for i in range(k, len(h) - k) if h[i] == max(h[i - k:i + k + 1])]


def pivots_low(l, k=2):
    return [i for i in range(k, len(l) - k) if l[i] == min(l[i - k:i + k + 1])]


def resistance(trigger, mo, wk, dy):
    """أدنى منطقة متعددة اللمسات فوق نقطة الدخول (شهري ← أسبوعي ← يومي، على الذيول)."""
    pts = []
    for name, d, cut in (("شهرية", mo, 1), ("أسبوعية", wk, 2), ("يومية", dy, 10)):
        if d is None or len(d) <= cut + 5: continue
        h = d["high"].tolist()[:-cut]
        pts += [(h[i], name) for i in pivots_high(h) if h[i] > trigger]
    pts.sort()
    i = 0
    while i < len(pts):
        zone = [p for p in pts if pts[i][0] <= p[0] <= pts[i][0] * (1 + ALIGN_TOL)]
        if len(zone) >= MIN_TOUCH:
            tfs = {z[1] for z in zone}
            label = "شهرية" if "شهرية" in tfs else ("أسبوعية" if "أسبوعية" in tfs else "يومية")
            return round(min(z[0] for z in zone), 2), round(max(z[0] for z in zone), 2), len(zone), label
        i += 1
    return None, None, 0, None


def earnings_note(r, today):
    er = r.get("earnings_release_next_date")
    if not er: return None, ""
    d = dt.datetime.utcfromtimestamp(er).date()
    days = (d - today).days
    return d.isoformat(), (f"النتائج {d:%m-%d}: لا دخول قبلها" if 0 <= days <= 14 else "")


def build_row(r, grp, prev, d1, wk, mo, spx_ok, today, mention=None):
    s = r["name"]; c = r["close"]
    row = {"sym": s, "group": grp, "sector": r.get("sector"), "close": c,
           "rs1m": round((r["Perf.1M"] or 0) - SPX["Perf.1M"], 1) if r.get("Perf.1M") is not None else None,
           "rs3m": round((r["Perf.3M"] or 0) - SPX["Perf.3M"], 1) if r.get("Perf.3M") is not None else None,
           "ext10w": round((c / r["SMA10|1W"] - 1) * 100, 1) if r.get("SMA10|1W") else None,
           "fromHigh": round((c / r["price_52_week_high"] - 1) * 100, 1) if r.get("price_52_week_high") else None,
           "salesG": round(r["total_revenue_yoy_growth_fq"], 1) if r.get("total_revenue_yoy_growth_fq") is not None else None,
           "above50": "نعم" if gt(c, r.get("SMA50")) else "لا",
           "fv_sector": None, "fv_sector_rank": None, "fv_industry": None, "fv_industry_rank": None}
    if mention:
        row.update(mention)
    if d1 is None:
        row.update(status="البيانات غير كافية", shape=None, next="لا شموع يومية لهذا السهم في السحابة", needs_eye=False)
        return row
    o, h, l, cl, v = (d1[x].tolist() for x in ("open", "high", "low", "close", "volume"))
    sh = detect(o, h, l, cl, v)
    shape = sh.get("shape", "لا شكل")
    prev_high = h[-2] if len(h) > 1 else None
    if shape in ("VCP", "شيك أوت"):
        trig, stop, src = round(sh["pivot"], 2), round(sh["stop"], 2), "من الشكل"
    elif prev and prev.get("trigger") and prev.get("stop") and c >= prev["stop"]:
        trig, stop, src = prev["trigger"], prev["stop"], f"مراقبة، مستويات البطاقة السابقة"
    elif prev and prev.get("trigger") and prev.get("stop") and c < prev["stop"]:
        trig, stop, src = prev["trigger"], prev["stop"], "أُبطلت"
    else:
        top20 = max(h[-20:]); lows = [i for i in pivots_low(l) if l[i] < c]
        trig = round(top20 + 0.01, 2)
        stop = round(l[lows[-1]] - 0.01, 2) if lows else round(min(l[-20:]) - 0.01, 2)
        src = "مراقبة، مستويات جديدة"
    stop_pct = round((trig - stop) / trig * 100, 1) if trig and stop and trig > stop else None
    rlo, rhi, touches, rtf = resistance(trig, mo, wk, d1)
    rr = round((rlo - trig) / (trig - stop), 2) if (rlo and stop_pct) else None
    chase = c > trig * 1.03
    cond_stop = stop_pct is not None and stop_pct <= 8
    cond_rr = rlo is None or (rr is not None and rr >= 3)
    cond_trigger = gt(c, trig) and gt(c, prev_high) and not chase and shape in ("VCP", "شيك أوت")
    e_date, e_txt = earnings_note(r, today)
    if src == "أُبطلت" or (stop and c < stop):
        status = "أُبطلت الفرضية"
    elif spx_ok and cond_stop and cond_rr and cond_trigger:
        status = "تحقق شرط الدخول"
    elif c <= trig and c >= trig * (1 - NEAR) and cond_stop and not chase and shape in ("VCP", "شيك أوت"):
        status = "اقتراب"
    else:
        status = "تحت المراقبة"
    head = (f"الشكل: {shape}، {sh.get('note','')}" if shape in ("VCP", "شيك أوت") else "لا شكل من الكورس بعد: مستويات للمراقبة فقط")
    miss = []
    if not spx_ok: miss.append("السوق لا يخدم (S&P 500 تحت متوسط 50)")
    if not cond_stop: miss.append(f"الوقف {stop_pct}% أوسع من 8%" if stop_pct else "لا وقف صالح")
    elif stop_pct > 6: miss.append(f"الوقف {stop_pct}% مقبول بحده الأعلى والأفضل 5–6%")
    if rlo is None: miss.append("لا مقاومة فوق السعر على الشهري والأسبوعي واليومي (قمة تاريخية)")
    else:
        miss.append(f"المقاومة التالية {rlo:g}–{rhi:g} ({rtf}، اختُبرت {touches} مرات)" + ("" if cond_rr else f"، العائد {rr} أقل من 3"))
    if chase: miss.append("لا مطاردة، وتُنتظر قاعدة جديدة")
    if r.get("SMA50") and c < r["SMA50"]: miss.append("تحت متوسط 50")
    if e_txt: miss.append(e_txt)
    row.update(trigger=trig, stop=stop, stopPct=stop_pct, resistance=rlo, rr=rr, earnings=e_date,
               cond_market="نعم" if spx_ok else "لا", cond_stop="نعم" if cond_stop else "لا",
               cond_trigger="نعم" if cond_trigger else "لا", cond_rr="نعم" if cond_rr else "لا",
               status=status, shape=shape, levels_src=src, prevHigh=prev_high,
               next=head + "؛ " + "؛ ".join(miss),
               needs_eye=bool(status in ("اقتراب", "تحقق شرط الدخول")
                              or (prev and prev.get("shape") in ("VCP", "شيك أوت") and shape not in ("VCP", "شيك أوت"))
                              or (trig and trig * (1 - NEAR) <= c <= trig * 1.03)),
               eye_reason="؛ ".join(x for x in (
                   "قريب من الدخول أو محقق له" if status in ("اقتراب", "تحقق شرط الدخول") or (trig and trig * (1 - NEAR) <= c <= trig * 1.03) else "",
                   f"العين السابقة رأت {prev.get('shape')} والكاشف لم يره" if (prev and prev.get("shape") in ("VCP", "شيك أوت") and shape not in ("VCP", "شيك أوت")) else "") if x))
    return row


def main():
    global SPX
    ry = dt.datetime.utcnow() + dt.timedelta(hours=3)
    date = sys.argv[1] if len(sys.argv) > 1 else ry.strftime("%Y-%m-%d")
    today = ry.date()
    prev_card = json.load(open(os.path.join(ROOT, "us", "card.json"), encoding="utf-8"))
    prev = {r["sym"]: r for r in prev_card.get("rows", [])}
    lect = {s for s, r in prev.items() if r.get("group") == "ذكره المحاضر"}
    rows, SPX = screen()
    spx_ok = gt(SPX["close"], SPX["SMA50"])
    base = lambda r: gt(r["close"], r.get("SMA30|1W")) and gt(r["close"], r.get("SMA200")) and (r.get("total_revenue_yoy_growth_fq") or -1e9) >= 25
    cand = lambda r: base(r) and gt(r["close"], r.get("SMA20")) and gt(r.get("Perf.1M"), SPX["Perf.1M"]) and gt(r.get("Perf.3M"), SPX["Perf.3M"])
    by = {r["name"]: r for r in rows}
    by.update({r["name"]: r for r in extra_rows(lect - set(by))})
    passing = [r for r in rows if cand(r)]
    import tvDatafeed as tvd
    tv = tvd.TvDatafeed()
    out, missing = [], []
    todo = [(s, "ذكره المحاضر") for s in sorted(lect)] + [(r["name"], "مرشح") for r in passing if r["name"] not in lect]
    for s, grp in todo:
        r = by.get(s)
        if not r:
            missing.append(s); continue
        ex = r.get("exchange") or "NASDAQ"
        d1 = bars(tv, tvd, s, ex, tvd.Interval.in_daily, 300)
        wk = bars(tv, tvd, s, ex, tvd.Interval.in_weekly, 260)
        mo = bars(tv, tvd, s, ex, tvd.Interval.in_monthly, 240)
        out.append(build_row(r, grp, prev.get(s), d1, wk, mo, spx_ok, today))
        time.sleep(0.2)
    cands = [x for x in out if x["group"] == "مرشح"]
    cands.sort(key=lambda x: -(by[x["sym"]].get("Perf.3M") or -1e9))
    spx_row = {"sym": "SPX", "name": "S&P 500", "group": "السوق", "close": SPX["close"], "sma20": SPX["SMA20"], "sma50": SPX["SMA50"],
               "sma200": SPX["SMA200"], "perf1m": round(SPX["Perf.1M"], 1), "perf3m": round(SPX["Perf.3M"], 1), "perfY": round(SPX["Perf.Y"], 1),
               "structure": None, "lastLow": None, "prevLow": None, "lastHigh": None, "candCount": len(passing),
               "status": "يخدم" if spx_ok else "لا يخدم", "next": None, "fv_best_sector": None, "fv_best_industry": None,
               "source": "cloud-auto", "needs_eye": True}
    card = [spx_row] + [x for x in out if x["group"] == "ذكره المحاضر"] + cands
    os.makedirs(os.path.join(ROOT, "cards_us"), exist_ok=True)
    json.dump(card, open(os.path.join(ROOT, "cards_us", f"{date}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    meta = {"date": date, "computed_utc": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "screened": len(rows), "passing": len(passing),
            "lecturer_rows": len(lect), "rows": len(card) - 1, "missing_symbols": missing,
            "status": Counter(x["status"] for x in out), "shape": Counter(x.get("shape") for x in out),
            "needs_eye": [x["sym"] for x in out if x.get("needs_eye")], "spx_serves": spx_ok, "prev_card_date": prev_card.get("date")}
    json.dump(meta, open(os.path.join(ROOT, "cards_us", f"{date}_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
