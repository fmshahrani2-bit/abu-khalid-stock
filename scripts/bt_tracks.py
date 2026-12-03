"""اختبار المرشح الجديد بمسارين مقابل المرشح الحالي (طلب المستخدم 2026-12-03، نص المواصفات الملصق).
مصدر كل شرط:
  [أبو خالد] بيتا ≥ 1 والأفضل ≥ 1.5 (S31 07:46–08:09)؛ غير ممتد < 7% عن متوسط 9 (S34)؛ فوق متوسط 200 (S16).
  [المواصفات الملصقة، ليست من كلامه] قوة 3 أشهر أعلى 10%، عائد سنة ≥ 50%، تذبذب أعلى 20%، هبوط ≥ 30% من القمة، شركات كبيرة، حجم مرتفع أثناء الهبوط.
  [تعريف آلي لتنفيذ المواصفات، معلن] "شركة كبيرة" = أعلى 30% قيمة سوقية؛ "حجم مرتفع أثناء الهبوط" = متوسط حجم 10 جلسات > متوسط 50؛
  التذبذب = مدى 10 جلسات (أعلى/أدنى − 1)؛ البيتا = 250 جلسة مقابل المؤشر؛ القيمة السوقية التاريخية ≈ الحالية × سعر اليوم ÷ السعر الحالي.
المسارات:
  OLD   = المرشح الحالي (كما في bt_theory v1): الفلتر + القطاع الأقوى + القبلة + قوة 3 أشهر، غير الممتد أولاً. أعلى 15.
  A     = استبعاد: بيتا ≥ 1، فوق 200، غير ممتد. ترتيب 0–100 = متوسط الترتيب المئوي لـ(قوة 3 أشهر، بيتا، عائد سنة، تذبذب)، ثم اليوم الصاعد. أعلى 15.
  A_strict = A + كل حدود المواصفات إلزامية (قوة أعلى 10%، عائد ≥ 50%، تذبذب أعلى 20%، بيتا ≥ 1.5 مفضل لا شرط).
  B     = قائمة مراقبة: كبيرة، هبوط ≥ 30% من قمة السنة، تحت متوسط 50 و200، حجم 10 > حجم 50. ترتيب بالقيمة السوقية. بلا حد عدد.
القياس: عائد 20 جلسة والفرق عن المؤشر بعد تكلفة 0.1% ذهاباً وإياباً (تقدير)، داخل العينة (النصف الأول) وخارجها (النصف الثاني)،
واستعادة أذكاره (58 مفردة للمسار A، و49 من قائمة الثيم للمسار B يوم 11-20)، ومتوسط البيتا، ونسبة الأسهم الهادئة (تذبذب في الثلث الأدنى).
"""
import os, glob, json, pandas as pd, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COST = 0.1
T = pd.read_csv(f"{ROOT}/bt/hist_us/SPX.csv", index_col=0, parse_dates=True); T["sma50"] = T.close.rolling(50).mean()
META = json.load(open(f"{ROOT}/bt/meta_us.json"))
tr = T.close.pct_change()
D = {}
for f in glob.glob(f"{ROOT}/bt/hist_us/*.csv"):
    s = os.path.basename(f)[:-4]
    if s == "SPX": continue
    d = pd.read_csv(f, index_col=0, parse_dates=True).reindex(T.index).dropna()
    if len(d) < 300: continue
    c, t, v = d.close, T.close.reindex(d.index), d.volume
    x = pd.DataFrame(index=d.index)
    m = {n: c.rolling(n).mean() for n in (9, 20, 50, 150, 200)}
    r = c.pct_change(); ti = tr.reindex(d.index)
    x["beta"] = r.rolling(250).cov(ti) / ti.rolling(250).var()
    x["rs1"] = (c / c.shift(21) - t / t.shift(21)) * 100
    x["rs3"] = (c / c.shift(63) - t / t.shift(63)) * 100
    x["yr"] = (c / c.shift(250) - 1) * 100
    x["vol10"] = (d.high.rolling(10).max() / d.low.rolling(10).min() - 1) * 100
    x["dd"] = (c / d.high.rolling(250).max() - 1) * 100
    x["ext9"] = (c / m[9] - 1) * 100
    x["above200"] = c > m[200]; x["below50_200"] = (c < m[50]) & (c < m[200])
    x["up"] = c > c.shift(1)
    x["v10_50"] = v.rolling(10).mean() / v.rolling(50).mean()
    mc = (META.get(s) or {}); x["mcap"] = mc.get("mcap", np.nan) * c / mc["close"] if mc.get("close") else np.nan
    x["old_ok"] = ((c / c.shift(250) - 1 > .20) & (c > m[150]) & (c > m[200]) & (c > m[20]) & (x.rs1 > 0) & (x.rs3 > 0))
    x["kiss"] = ((d.low <= m[20] * 1.02) & (c > m[20])) | ((d.low <= m[50] * 1.02) & (c > m[50]))
    x["w"] = (c / c.shift(5) - 1) * 100
    x["sec"] = mc.get("sector")
    x["r20"] = (c.shift(-20) / c - 1) * 100 - COST
    x["x20"] = x.r20 - (t.shift(-20) / t - 1) * 100
    D[s] = x
idx = T.index
days = [d for i, d in enumerate(idx) if i >= 300 and i % 5 == 0]
mention_days = set()
fe = json.load(open(f"{ROOT}/picks/features.json"))
singles = [v for v in fe.values() if v["market"] == "us" and "18752" not in (v.get("source") or "")]
theme = [v for v in fe.values() if "18752" in (v.get("source") or "")]
def asof(dt): return idx[idx.searchsorted(pd.Timestamp(dt), side="right") - 1]
extra_days = {asof(m["date"]) for m in singles + theme}
pct = lambda s: s.rank(pct=True) * 100

def select(day):
    snap = pd.DataFrame({s: x.loc[day] for s, x in D.items() if day in x.index}).T
    for col in ("beta", "rs1", "rs3", "yr", "vol10", "dd", "ext9", "v10_50", "mcap", "w", "r20", "x20"): snap[col] = pd.to_numeric(snap[col], errors="coerce")
    snap = snap[snap.yr.notna() & snap.beta.notna()]
    P = {k: pct(snap[k]) for k in ("rs3", "beta", "yr", "vol10", "mcap")}
    secw = snap[snap.yr > 20].groupby("sec").w.median(); cnt = snap[snap.yr > 20].groupby("sec").size()
    secw = secw[cnt >= 5]; best = secw.idxmax() if len(secw) else None
    o = snap[snap.old_ok == True].copy(); o["near"] = o.ext9 < 7; o["sb"] = o.sec == best
    OLD = o.sort_values(["near", "sb", "kiss", "rs3"], ascending=False).head(15)
    a = snap[(snap.beta >= 1) & (snap.above200 == True) & (snap.ext9 < 7)].copy()
    a["score"] = (P["rs3"][a.index] + P["beta"][a.index] + P["yr"][a.index] + P["vol10"][a.index]) / 4
    a["upi"] = a.up.astype(bool)
    A = a.sort_values(["score", "upi"], ascending=False).head(15)
    As = a[(P["rs3"][a.index] >= 90) & (a.yr >= 50) & (P["vol10"][a.index] >= 80)]
    B = snap[(P["mcap"] >= 70) & (snap.dd <= -30) & (snap.below50_200 == True) & (snap.v10_50 > 1)].sort_values("mcap", ascending=False)
    return snap, P, {"OLD": OLD, "A": A, "A_strict": As, "B": B}

rows = {k: [] for k in ("OLD", "A", "A_strict", "B")}
quiet = {k: [] for k in rows}; betas = {k: [] for k in rows}
half = days[len(days) // 2]
for day in days:
    snap, P, S = select(day)
    for k, g in S.items():
        for s, r in g.iterrows():
            rows[k].append({"date": day, "sym": s, "x20": r.x20, "r20": r.r20, "oos": day >= half, "mkt_up": bool(T.close[day] > T.sma50[day])})
            quiet[k].append(P["vol10"][s] < 34); betas[k].append(r.beta)

def summ(rs):
    df = pd.DataFrame(rs).dropna(subset=["x20"])
    if df.empty: return {"n": 0}
    f = lambda g: {"n": len(g), "dates": g.date.nunique(), "ret20_net": round(g.r20.mean(), 2), "exc20_net": round(g.x20.mean(), 2),
                   "exc20_bydate": round(g.groupby("date").x20.mean().mean(), 2), "beat%": round((g.x20 > 0).mean() * 100, 1)}
    return {"all": f(df), "in_sample": f(df[~df.oos]), "out_of_sample": f(df[df.oos]),
            "market_below50": f(df[~df.mkt_up]) if (~df.mkt_up).any() else None, "market_above50": f(df[df.mkt_up]) if df.mkt_up.any() else None}

res = {"period": [str(days[0].date()), str(days[-1].date())], "split": str(half.date()), "tracks": {}}
for k in rows:
    res["tracks"][k] = {**summ(rows[k]), "avg_beta": round(float(np.nanmean(betas[k])), 2) if betas[k] else None,
                        "quiet_share%": round(float(np.mean(quiet[k])) * 100, 1) if quiet[k] else None}
# الاستعادة يوم الذكر نفسه
rec = {"singles": {"n": 0, "OLD": 0, "A": 0, "A_strict": 0, "A_passes_exclusion": 0}, "theme": {"n": 0, "B": 0}}
cache = {}
for grp, ms in (("singles", singles), ("theme", theme)):
    for m in ms:
        s = m["sym"].replace(".", "_")
        if s not in D: continue
        day = asof(m["date"])
        if day not in cache: cache[day] = select(day)
        snap, P, S = cache[day]
        if s not in snap.index: continue
        rec[grp]["n"] += 1
        if grp == "singles":
            for k in ("OLD", "A", "A_strict"): rec[grp][k] += int(s in S[k].index)
            r = snap.loc[s]; rec[grp]["A_passes_exclusion"] += int(r.beta >= 1 and bool(r.above200) and r.ext9 < 7)
        else:
            rec[grp]["B"] += int(s in S["B"].index)
res["recall"] = rec
# الأسهم الهادئة وتطابق بيتا أذكاره
bs = [D[m["sym"].replace(".", "_")].loc[asof(m["date"]), "beta"] for m in singles if m["sym"].replace(".", "_") in D]
res["lecturer_singles_beta"] = {"median": round(float(np.nanmedian(bs)), 2), "share_ge_1": round(float(np.mean([b >= 1 for b in bs if b == b])) * 100, 1),
                                "share_ge_1.5": round(float(np.mean([b >= 1.5 for b in bs if b == b])) * 100, 1)}
json.dump(res, open(f"{ROOT}/bt/result_tracks.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
