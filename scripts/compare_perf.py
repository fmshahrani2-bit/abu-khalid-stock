"""مقارنة أداء أذكار أبو خالد بأداء ترشيحاتي (طلب المستخدم 2026-12-03: "ابغاك تقارن اداءك بأداء ابو خالد").

لكل سهم: سعر الإغلاق يوم أول ذكر (أو أول ترشيح)، ثم العائد حتى آخر إغلاق، والعائد بعد 5 جلسات،
وأقصى صعود وأقصى هبوط بعد الذكر، وعائد المؤشر في الفترة نفسها، والفرق عنه.
لا قواعد دخول ولا خروج هنا: قياس لما بعد الذكر فقط، مثل ret5/ret20 في picks/features.json.
"""
import glob, json, os, time
import tvDatafeed as tvd

tv = tvd.TvDatafeed()
OUT = "picks/compare_perf.json"


def hist(sym, exs):
    for e in exs:
        for _ in range(2):
            try:
                d = tv.get_hist(sym, e, tvd.Interval.in_daily, n_bars=120)
                if d is not None and len(d):
                    d.index = d.index.normalize()
                    return d
            except Exception:
                time.sleep(2)
    return None


EXS = {"sa": ["TADAWUL"], "us": ["NASDAQ", "NYSE", "AMEX", "CBOE"]}
IDX = {"sa": hist("TASI", ["TADAWUL"]), "us": hist("SPX", ["SP"])}


def measure(sym, market, date):
    d = hist(sym, EXS[market])
    ix = IDX[market]
    if d is None or ix is None:
        return {"note": "لا بيانات"}
    import pandas as pd
    t = pd.Timestamp(date)
    pos = d.index.searchsorted(t, side="right") - 1      # إغلاق يوم الذكر أو آخر جلسة قبله
    ipos = ix.index.searchsorted(t, side="right") - 1
    if pos < 0 or ipos < 0:
        return {"note": "الذكر قبل بداية البيانات"}
    c0, i0 = float(d["close"].iloc[pos]), float(ix["close"].iloc[ipos])
    after = d.iloc[pos + 1:]
    r = lambda a, b: round((a / b - 1) * 100, 2)
    out = {"base_date": str(d.index[pos].date()), "close0": round(c0, 2), "last": round(float(d["close"].iloc[-1]), 2),
           "last_date": str(d.index[-1].date()), "sessions": len(after),
           "ret_now": r(float(d["close"].iloc[-1]), c0), "idx_now": r(float(ix["close"].iloc[-1]), i0)}
    out["excess_now"] = round(out["ret_now"] - out["idx_now"], 2)
    if len(after) >= 5:
        i5 = ix.index.searchsorted(after.index[4], side="right") - 1
        out["ret5"] = r(float(after["close"].iloc[4]), c0)
        out["excess5"] = round(out["ret5"] - r(float(ix["close"].iloc[i5]), i0), 2)
    if len(after):
        out["max_up"] = r(float(after["high"].max()), c0)
        out["max_dn"] = r(float(after["low"].min()), c0)
    return out


res = {"computed": time.strftime("%Y-%m-%d"), "lecturer": [], "mine": []}

# أذكاره (كلها، ويُفرز لاحقاً حسب التاريخ ونوع الذكر)
for m in json.load(open("picks/mentions.json")):
    kind = "قائمة" if any(w in (m.get("source") or "") + (m.get("words") or "") for w in ("قائمة", "18752", "ثيم")) else "مفرد"
    res["lecturer"].append({"sym": m["sym"], "market": m["market"], "date": m["date"], "kind": kind, **measure(m["sym"], m["market"], m["date"])})

# ترشيحاتي: أول يوم ظهر فيه السهم في قوائم nominate/<date>.json
first = {}
for f in sorted(glob.glob("nominate/20*.json")):
    d = json.load(open(f))
    for mk, v in d.get("markets", {}).items():
        for p in v.get("top", []):
            first.setdefault((p["sym"], mk), d["date"])
for (sym, mk), date in sorted(first.items(), key=lambda x: x[1]):
    res["mine"].append({"sym": sym, "market": mk, "date": date, **measure(sym, mk, date)})


def summ(rows):
    ok = [x for x in rows if "ret_now" in x]
    if not ok:
        return {"n": 0}
    avg = lambda k: round(sum(x[k] for x in ok if k in x) / max(1, sum(1 for x in ok if k in x)), 2)
    return {"n": len(ok), "avg_ret_now": avg("ret_now"), "avg_excess_now": avg("excess_now"),
            "beat_index": sum(1 for x in ok if x["excess_now"] > 0),
            "avg_ret5": avg("ret5"), "avg_excess5": avg("excess5"), "avg_max_up": avg("max_up"), "avg_max_dn": avg("max_dn")}


start = min(first.values()) if first else "2026-11-18"
lect_win = [x for x in res["lecturer"] if x["date"] >= start]
res["summary"] = {
    "window_from": start,
    "lecturer_all_in_window": summ(lect_win),
    "lecturer_single_in_window": summ([x for x in lect_win if x["kind"] == "مفرد"]),
    "lecturer_lists_in_window": summ([x for x in lect_win if x["kind"] == "قائمة"]),
    "mine": summ(res["mine"]),
    "mine_sa": summ([x for x in res["mine"] if x["market"] == "sa"]),
    "mine_us": summ([x for x in res["mine"] if x["market"] == "us"]),
    "lecturer_us_in_window": summ([x for x in lect_win if x["market"] == "us"]),
    "lecturer_sa_in_window": summ([x for x in lect_win if x["market"] == "sa"]),
    "overlap": sorted({x["sym"] for x in res["mine"]} & {x["sym"] for x in lect_win}),
}
os.makedirs("picks", exist_ok=True)
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(res["summary"], ensure_ascii=False, indent=1))
