"""اختبار وحدة Theme Recovery Watchlist تاريخياً (بحث فقط، لا يُدمج في أداء المرشح).
يجيب: هل القائمة تكتشف شركات تتعافى لاحقاً، أم تجمع شركات هابطة فقط؟
لكل سهم: أول اكتشاف في فترة الاختبار، ثم تتبع المراحل يوماً بيوم ببيانات حتى ذلك اليوم.
المقارنة الأساسية: كل الشركات الكبيرة في نفس أيام الاكتشاف (خط أساس).
"""
import os, sys, glob, json, pandas as pd, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from theme_lib import indicators, stage_at, STAGES, DD_MIN, MCAP_PCT

CFG = {"us": ("hist_us", "SPX", "meta_us.json"), "sa": ("hist", "TASI", "meta_sa.json")}
HZ = (20, 60, 120)
out = {}
for mk, (hd, idx, meta) in CFG.items():
    M = json.load(open(f"{ROOT}/bt/{meta}"))
    T = pd.read_csv(f"{ROOT}/bt/{hd}/{idx}.csv", index_col=0, parse_dates=True)
    X, MC = {}, {}
    for f in glob.glob(f"{ROOT}/bt/{hd}/*.csv"):
        s = os.path.basename(f)[:-4]
        if s == idx or not (M.get(s) or {}).get("close"): continue
        d = pd.read_csv(f, index_col=0, parse_dates=True).reindex(T.index).dropna()
        if len(d) < 300: continue
        X[s] = indicators(d)
        MC[s] = M[s]["mcap"] * d.close / M[s]["close"]
    mc = pd.DataFrame(MC).reindex(T.index)
    mcp = mc.rank(axis=1, pct=True) * 100
    dd = pd.DataFrame({s: x.dd for s, x in X.items()}).reindex(T.index)
    start = T.index[300]
    cond = ((mcp >= MCAP_PCT) & (dd <= DD_MIN)).fillna(False)
    disc = cond & ~cond.shift(1, fill_value=False)   # اكتشاف جديد: أول يوم يتحقق فيه الشرط (لا الأسهم الهابطة أصلاً يوم بداية الاختبار)
    disc = disc[disc.index >= start]
    large = (mcp >= MCAP_PCT)[mcp.index >= start]
    tix = {t: i for i, t in enumerate(T.index)}
    recs = []
    for s in X:
        hits = disc.index[disc[s].fillna(False)]
        if not len(hits): continue
        t0 = hits[0]; x = X[s]; i0 = x.index.get_loc(t0)
        first = {}
        for i in range(i0, len(x)):
            st = stage_at(x, i, i0)
            first.setdefault(st, i - i0)
        r = {"sym": s, "date": str(t0.date()), "avail": len(x) - 1 - i0, "mcap_pct": round(float(mcp.at[t0, s]), 0), "dd0": round(float(x.dd.iloc[i0]), 1)}
        for st in STAGES[2:]: r[f"days_to_{st}"] = first.get(st)
        rr = [v for v in (first.get("Recovery Evidence"), first.get("Ready for Review")) if v is not None]
        r["days_to_Recovery Evidence"] = min(rr) if rr else None   # المراحل ليست متتابعة إلزامياً: "أدلة تعافٍ أو أكثر"
        ti = tix[t0]
        for h in HZ:
            if i0 + h < len(x) and ti + h < len(T):
                r[f"ret{h}"] = round((x.close.iloc[i0 + h] / x.close.iloc[i0] - 1) * 100, 2)
                r[f"exc{h}"] = round(r[f"ret{h}"] - (T.close.iloc[ti + h] / T.close.iloc[ti] - 1) * 100, 2)
                r[f"still_dd30_{h}"] = bool(x.dd.iloc[i0 + h] <= DD_MIN)
        recs.append(r)
    df = pd.DataFrame(recs)
    # خط الأساس: كل الشركات الكبيرة في نفس أيام الاكتشاف
    base = {h: [] for h in HZ}
    for t0 in sorted(set(pd.to_datetime(df.date))):
        ti = tix[t0]
        for h in HZ:
            if ti + h >= len(T): continue
            ix = (T.close.iloc[ti + h] / T.close.iloc[ti] - 1) * 100
            for s in large.columns[large.loc[t0].fillna(False)]:
                x = X[s]
                if t0 in x.index:
                    i = x.index.get_loc(t0)
                    if i + h < len(x): base[h].append((x.close.iloc[i + h] / x.close.iloc[i] - 1) * 100 - ix)
    res = {"discovered": len(df), "period_from": str(start.date()), "period_to": str(T.index[-1].date()), "horizons": {}}
    for h in HZ:
        g = df[df.avail >= h]
        if g.empty: res["horizons"][h] = {"n": 0}; continue
        res["horizons"][h] = {
            "n": len(g),
            "reached_Base%": round(g[f"days_to_Base Formation"].le(h).mean() * 100, 1),
            "reached_Recovery%": round(g[f"days_to_Recovery Evidence"].le(h).mean() * 100, 1),
            "reached_Ready%": round(g[f"days_to_Ready for Review"].le(h).mean() * 100, 1),
            "still_down30%": round(g[f"still_dd30_{h}"].mean() * 100, 1),
            "avg_exc": round(g[f"exc{h}"].mean(), 2), "median_exc": round(g[f"exc{h}"].median(), 2),
            "beat%": round((g[f"exc{h}"] > 0).mean() * 100, 1),
            "baseline_large_avg_exc": round(float(np.mean(base[h])), 2) if base[h] else None,
            "baseline_large_beat%": round(float(np.mean([b > 0 for b in base[h]])) * 100, 1) if base[h] else None}
    # دقة الاكتشاف: أسهم قائمة الثيم 11-20
    if mk == "us":
        fe = json.load(open(f"{ROOT}/picks/features.json"))
        th = [v["sym"].replace(".", "_") for v in fe.values() if "18752" in (v.get("source") or "")]
        t = T.index[T.index.searchsorted(pd.Timestamp("2026-11-20"), side="right") - 1]
        n_in = [s for s in th if s in mcp.columns]
        hit = [s for s in n_in if bool(mcp.at[t, s] >= MCAP_PCT) and bool(dd.at[t, s] <= DD_MIN)]
        res["theme_1120_recall"] = {"in_data": len(n_in), "detected": len(hit), "detected_syms": hit,
                                    "large_only": sum(bool(mcp.at[t, s] >= MCAP_PCT) for s in n_in),
                                    "dd30_only": sum(bool(dd.at[t, s] <= DD_MIN) for s in n_in)}
    out[mk] = res
    df.to_csv(f"{ROOT}/theme/bt_theme_{mk}.csv", index=False)
    print(mk, json.dumps(res, ensure_ascii=False, indent=1))
json.dump(out, open(f"{ROOT}/theme/bt_theme.json", "w"), ensure_ascii=False, indent=1)
