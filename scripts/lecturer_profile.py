"""فهم طريقة اختيار أبو خالد (طلب المستخدم 2026-12-03 "ابغاك تفهم الطريقة اللي يستخدمها"):
لكل ذكر مفرد، ترتيب السهم المئوي بين كل أسهم السوق في يوم الذكر نفسه على خصائص سعرية. وصف فقط، بلا حدود."""
import os, glob, json, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = pd.read_csv(f"{ROOT}/bt/hist_us/SPX.csv", index_col=0, parse_dates=True)
M = json.load(open(f"{ROOT}/bt/meta_us.json"))
F = {}
for f in glob.glob(f"{ROOT}/bt/hist_us/*.csv"):
    s = os.path.basename(f)[:-4]
    if s == "SPX": continue
    d = pd.read_csv(f, index_col=0, parse_dates=True).reindex(T.index).dropna()
    if len(d) < 260: continue
    c, t, v = d.close, T.close.reindex(d.index), d.volume
    x = pd.DataFrame(index=d.index)
    x["يوم"] = (c / c.shift(1) - 1) * 100
    x["أسبوع"] = (c / c.shift(5) - 1) * 100
    x["قوة نسبية شهر"] = (c / c.shift(21) - t / t.shift(21)) * 100
    x["قوة نسبية 3 أشهر"] = (c / c.shift(63) - t / t.shift(63)) * 100
    x["عائد سنة"] = (c / c.shift(250) - 1) * 100
    x["البعد عن قمة السنة"] = (c / d.high.rolling(250).max() - 1) * 100
    for n in (9, 20, 50, 200): x[f"البعد عن متوسط {n}"] = (c / c.rolling(n).mean() - 1) * 100
    x["حجم اليوم/متوسط 50"] = v / v.rolling(50).mean()
    x["مدى 10 أيام"] = ((d.high.rolling(10).max() / d.low.rolling(10).min()) - 1) * 100
    x["القيمة السوقية"] = (M.get(s) or {}).get("mcap")
    F[s] = x
fe = json.load(open(f"{ROOT}/picks/features.json"))
ms = [v for v in fe.values() if v["market"] == "us" and "18752" not in (v.get("source") or "")]
lists = [v for v in fe.values() if "18752" in (v.get("source") or "")]
def ranks(group):
    out = []
    for m in group:
        s = m["sym"].replace(".", "_")
        if s not in F: continue
        day = F[s].index[F[s].index.searchsorted(pd.Timestamp(m["date"]), side="right") - 1]
        snap = pd.DataFrame({k: x.loc[day] for k, x in F.items() if day in x.index}).T.astype(float)
        out.append({"sym": m["sym"], "date": m["date"], **{c: round((snap[c] < snap.loc[s, c]).mean() * 100) for c in snap.columns},
                    **{"v_" + c: round(snap.loc[s, c], 1) for c in snap.columns}})
    return pd.DataFrame(out)
res = {}
for name, g in (("مفرد", ms), ("قائمة الثيم", lists)):
    df = ranks(g)
    cols = [c for c in df.columns if c not in ("sym", "date") and not c.startswith("v_")]
    res[name] = {"n": len(df), "median_percentile": {c: int(df[c].median()) for c in cols},
                 "median_value": {c: round(df["v_" + c].median(), 1) for c in cols},
                 "share_top_third": {c: int((df[c] >= 67).mean() * 100) for c in cols}}
    df.to_csv(f"{ROOT}/picks/lecturer_profile_{'single' if name=='مفرد' else 'theme'}.csv", index=False)
json.dump(res, open(f"{ROOT}/picks/lecturer_profile.json", "w"), ensure_ascii=False, indent=1)
for k, v in res.items():
    print(k, v["n"])
    for c in v["median_percentile"]: print(f"  {c}: ترتيب {v['median_percentile'][c]} | قيمة {v['median_value'][c]} | في الثلث الأعلى {v['share_top_third'][c]}%")

# للمقارنة: ترشيحاتي الأمريكية (أول ظهور لكل سهم)
first = {}
for f in sorted(glob.glob(f"{ROOT}/nominate/20*.json")):
    d = json.load(open(f))
    for p in d["markets"].get("us", {}).get("top", []): first.setdefault(p["sym"], d["date"])
mine = ranks([{"sym": s, "date": dt} for s, dt in first.items() if pd.Timestamp(dt) <= T.index[-1]])
cols = [c for c in mine.columns if c not in ("sym", "date") and not c.startswith("v_")]
res["ترشيحاتي"] = {"n": len(mine), "median_percentile": {c: int(mine[c].median()) for c in cols},
                   "median_value": {c: round(mine["v_" + c].median(), 1) for c in cols}}
json.dump(res, open(f"{ROOT}/picks/lecturer_profile.json", "w"), ensure_ascii=False, indent=1)
print("ترشيحاتي", len(mine)); [print(f"  {c}: ترتيب {res['ترشيحاتي']['median_percentile'][c]} | قيمة {res['ترشيحاتي']['median_value'][c]}") for c in cols]
