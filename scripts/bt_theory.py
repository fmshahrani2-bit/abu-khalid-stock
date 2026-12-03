"""اختبار "نظرية أبو خالد" في الاختيار مقابل المرشح الحالي (طلب المستخدم 2026-12-03: "ابغاك تطبق نظريته ونختبرها").

لكل تاريخ اختبار (كل 5 جلسات، بيانات حتى ذلك اليوم فقط) يُحسب:
  الفلتر المشترك (كما في nominate.py وbt_2026.py): عائد 250 جلسة > 20%، فوق متوسط 150 (30 أسبوعاً) و200، فوق متوسط 20 (S16)،
  وأقوى من المؤشر 21 و63 جلسة.
  v1 = المرشح الحالي: القطاع الأقوى ثم "القبلة" (لمس 20/50 بهامش 2%) ثم الأقوى 3 أشهر، وغير الممتد أولاً (< 7% عن متوسط 9، S34). أعلى 15.
  v2 = نظريته بكلامه:
    - "السهم إذا كان لأول مرة يصطدم بمتوسط 21 غالبا سيرتد… ترند صاعد"، وكذلك 50 و200 (17831، ENT-15) ← لمس أول للمتوسط منذ صعد فوقه،
      أي القاع ≤ المتوسط والإغلاق فوقه، ولا لمس قبله منذ آخر إغلاق تحته.
    - "أميل نحو شراء التراجع وليس الاختراق" (17441) ← اللمس الأول يتقدم.
    - "أفضل قطاع في الأسبوع" (S24-01) و"القطاع الأفضل… السهم الأقل تصحيحاً فيه" (S36 53:53) ← القطاع الأقوى، ثم الأقرب لقمة السنة.
    - "7 إلى 8% مع كل صعود عن متوسط 9" (S34) ← غير الممتد فقط.
    v2_core = كل من حقق اللمس الأول في الفلتر (بلا حد عدد)؛ v2_top = أعلى 15 بالترتيب أعلاه.
  all = كل من اجتاز الفلتر.
القياس: عائد 5 و10 و20 جلسة من إغلاق يوم الاختيار، والفرق عن المؤشر. هذا قياس للاختيار فقط؛ الدخول تحكمه قواعد الكورس.
لا يُختبر: قائمة الثيم (اختيار بشري للثيم)، ووسم الإعلان القريب (لا تواريخ نتائج تاريخية)، واتجاه الأموال بكلامه في وقته.
انحياز معلن: قائمة الأسهم من اليوم (الأمريكي: قيمة ≥ 2 مليار وسيولة ≥ 500 ألف).
"""
import os, glob, json, pandas as pd, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = {"us": ("hist_us", "SPX", "meta_us.json"), "sa": ("hist", "TASI", "meta_sa.json")}
H = (5, 10, 20)
out = {"note": __doc__.strip().splitlines()[0], "markets": {}}


def first_touch(d, n):
    """لمس أول للمتوسط n منذ آخر إغلاق تحته."""
    ma = d.close.rolling(n).mean()
    below = d.close < ma
    touch = (d.low <= ma) & (d.close > ma)
    grp = below.cumsum()                       # كل فترة فوق المتوسط لها رقم
    prior = touch.groupby(grp).cumsum() - touch.astype(int)
    return touch & (prior == 0) & ~below


for mk, (hd, idx, meta) in CFG.items():
    M = json.load(open(os.path.join(ROOT, "bt", meta)))
    T = pd.read_csv(os.path.join(ROOT, "bt", hd, f"{idx}.csv"), index_col=0, parse_dates=True)
    T["sma50"] = T.close.rolling(50).mean()
    D = {}
    for f in glob.glob(os.path.join(ROOT, "bt", hd, "*.csv")):
        s = os.path.basename(f)[:-4]
        if s == idx: continue
        d = pd.read_csv(f, index_col=0, parse_dates=True).reindex(T.index).dropna()
        if len(d) < 300: continue
        c, t = d.close, T.close.reindex(d.index)
        for n in (9, 20, 21, 50, 150, 200): d[f"m{n}"] = c.rolling(n).mean()
        d["ok"] = ((c / c.shift(250) - 1 > .20) & (c > d.m150) & (c > d.m200) & (c > d.m20)
                   & (c / c.shift(21) - t / t.shift(21) > 0) & (c / c.shift(63) - t / t.shift(63) > 0))
        d["rs_ok"] = (c / c.shift(21) - t / t.shift(21) > 0) & (c / c.shift(63) - t / t.shift(63) > 0)
        d["rs3"] = (c / c.shift(63) - t / t.shift(63)) * 100
        d["w"] = (c / c.shift(5) - 1) * 100
        d["yr"] = c / c.shift(250) - 1
        d["f52"] = (c / d.high.rolling(250).max() - 1) * 100
        d["ext"] = (c / d.m9 - 1) * 100
        d["kiss"] = ((d.low <= d.m20 * 1.02) & (c > d.m20)) | ((d.low <= d.m50 * 1.02) & (c > d.m50))
        d["ft"] = first_touch(d, 21) | first_touch(d, 50) | first_touch(d, 200)
        for h in H:
            d[f"r{h}"] = (c.shift(-h) / c - 1) * 100
            d[f"x{h}"] = d[f"r{h}"] - (t.shift(-h) / t - 1) * 100
        d["sec"] = (M.get(s) or {}).get("sector")
        D[s] = d
    days = [x for i, x in enumerate(T.index) if i >= 300 and i % 5 == 0 and i < len(T) - 5]
    rows = {k: [] for k in ("all", "v1", "v2_core", "v2_top", "v2b_core")}
    per_date = []
    for day in days:
        snap = pd.DataFrame({s: d.loc[day] for s, d in D.items() if day in d.index}).T
        if snap.empty: continue
        snap = snap[snap.yr.notna()]
        secw = snap[snap.yr > .20].groupby("sec").w.median()
        secw = secw[snap[snap.yr > .20].groupby("sec").size() >= 5]
        best = secw.idxmax() if len(secw) else None
        f = snap[snap.ok == True].copy()
        if f.empty: continue
        f["sb"] = f.sec == best
        f["near"] = f.ext < 7
        v1 = f.sort_values(["near", "sb", "kiss", "rs3"], ascending=[False, False, False, False]).head(15)
        core = f[(f.ft == True) & f.near]
        v2 = f[f.near].sort_values(["ft", "sb", "f52"], ascending=[False, False, False]).head(15)
        # v2b: بلا شرط المرحلة الثانية ("حتى وإن كانت ليست في المرحلة 2"، 18752)، مع القوة النسبية واللمس الأول وعدم الامتداد
        v2b = snap[(snap.rs_ok == True) & (snap.ft == True) & (snap.ext < 7)]
        mkt_up = bool(T.close[day] > T.sma50[day])
        for k, g in (("all", f), ("v1", v1), ("v2_core", core), ("v2_top", v2), ("v2b_core", v2b)):
            for s, r in g.iterrows():
                rows[k].append({"date": str(day.date()), "sym": s, "mkt_up": mkt_up, **{f"r{h}": r[f"r{h}"] for h in H}, **{f"x{h}": r[f"x{h}"] for h in H}})
        per_date.append({"date": str(day.date()), "mkt_up": mkt_up, "passed": len(f), "core": len(core), "best_sector": best})

    def summ(rs):
        df = pd.DataFrame(rs)
        if df.empty: return {"n": 0}
        o = {"n": len(df), "dates": df.date.nunique()}
        for h in H:
            x = df.dropna(subset=[f"x{h}"])
            o[f"ret{h}"] = round(x[f"r{h}"].mean(), 2)
            o[f"exc{h}"] = round(x[f"x{h}"].mean(), 2)
            o[f"beat{h}"] = round((x[f"x{h}"] > 0).mean() * 100, 1)
            # متوسط على مستوى التاريخ (كل تاريخ وزن واحد) لتقليل أثر الأيام كثيرة الأسهم
            o[f"exc{h}_bydate"] = round(x.groupby("date")[f"x{h}"].mean().mean(), 2)
        return o

    res = {}
    for k, rs in rows.items():
        res[k] = {"all": summ(rs), "market_above50": summ([r for r in rs if r["mkt_up"]]), "market_below50": summ([r for r in rs if not r["mkt_up"]])}
    # تطابق مع أذكاره المفردة في يوم الذكر
    hit = {"mentions": 0, "in_universe": 0, "in_filter": 0, "in_v1": 0, "in_v2_core": 0, "in_v2_top": 0}
    sets = {k: {(r["date"], r["sym"]) for r in rows[k]} for k in rows}
    fe = json.load(open(os.path.join(ROOT, "picks", "features.json")))
    mentions = [v for v in fe.values() if v.get("market") == mk and "18752" not in (v.get("source") or "")]
    for m in mentions:
        hit["mentions"] += 1
        s = m["sym"].replace(".", "_")
        if s not in D: continue
        d = D[s]; t = pd.Timestamp(m["date"])
        pos = d.index.searchsorted(t, side="right") - 1
        if pos < 0: continue
        hit["in_universe"] += 1
        r = d.iloc[pos]
        if pd.notna(r.x20) or pd.notna(r.x5):
            rows.setdefault("lecturer", []).append({"date": m["date"], "sym": s, "mkt_up": bool(T.close.asof(t) > T.sma50.asof(t)),
                                                    **{f"r{h}": r[f"r{h}"] for h in H}, **{f"x{h}": r[f"x{h}"] for h in H}})
        hit["in_v2b_core"] = hit.get("in_v2b_core", 0) + int(bool(r.rs_ok) and bool(r.ft) and r.ext < 7)
        hit["rs_ok"] = hit.get("rs_ok", 0) + int(bool(r.rs_ok))
        if r.ok == True:
            hit["in_filter"] += 1
            hit["in_v2_core"] += int(bool(r.ft) and r.ext < 7)
    if "lecturer" in rows:
        res["lecturer"] = {"all": summ(rows["lecturer"]), "market_above50": summ([r for r in rows["lecturer"] if r["mkt_up"]]),
                           "market_below50": summ([r for r in rows["lecturer"] if not r["mkt_up"]])}
    hit["note"] = "in_v1/in_v2_top تحتاج تاريخ الذكر ضمن أيام الاختبار (كل 5 جلسات)، فلا تُحسب؛ in_v2_core محسوب يوم الذكر نفسه"
    out["markets"][mk] = {"period": [str(days[0].date()), str(days[-1].date())], "test_dates": len(per_date), "results": res,
                          "lecturer_match": hit, "per_date": per_date[-20:]}
    for k, v in res.items():
        a = v["all"]; print(mk, k, a.get("n"), a.get("dates"), "exc5", a.get("exc5"), "exc10", a.get("exc10"), "exc20", a.get("exc20"), "beat20", a.get("beat20"),
              "| below50 exc20", v["market_below50"].get("exc20"), "n", v["market_below50"].get("n"), "| above50 exc20", v["market_above50"].get("exc20"), "n", v["market_above50"].get("n"))
    print(mk, hit)

json.dump(out, open(os.path.join(ROOT, "bt", "result_theory.json"), "w"), ensure_ascii=False, indent=1)
