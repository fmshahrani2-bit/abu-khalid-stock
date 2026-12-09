"""اختبار تاريخي موسّع للكاشف: v1 (الإنتاج، vcp_v1_baseline) مقابل v2 المرشّح (vcp_v2_candidate) مقابل قراءة اللابتوب.
طلب المستخدم 2026-12-09: 20 جلسة أمريكية و20 جلسة سعودية على الأقل. قراءة فقط: لا يغيّر الإنتاج ولا أي قاعدة ولا مستويات التنبيه.

المدخل: analysis/vcp_ab/history_input.json
المخرج: analysis/vcp_ab/history_<end>.json و.md

اصطلاحات قياس (ليست قواعد تداول ولا تدخل في المنهج):
- الجلسات = آخر N جلسة للمؤشر (SPX للأمريكي، TASI للسعودي) حتى آخر شمعة مشتركة.
- لكل جلسة D: الكاشف يرى الشموع حتى D فقط (بلا نظر إلى المستقبل).
- حدث الدخول = أول جلسة يتحقق فيها شرط الدخول (المرحلة 2) لنفس (السهم، نقطة الدخول)؛ لا يُعدّ التكرار.
- النتيجة بعد الدخول: سعر الدخول = إغلاق يوم الإشارة، R = الدخول − الوقف.
  «ضرب الوقف أولاً» = أدنى سعر ≤ الوقف قبل بلوغ الدخول + 2R (2R من قاعدة الكورس لرفع الوقف إلى التعادل، EXIT-08).
  الاثنان في نفس الشمعة = يُحسب وقفاً (تحفظ). غير ذلك = مفتوحة حتى آخر شمعة.
  «ضرب الوقف أولاً» هو تعريف «التنبيه الكاذب» في هذا الاختبار.
"""
import csv, json, os, sys, time
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vcp_v1_baseline as V1
import vcp_v2_candidate as V2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis", "vcp_ab")
COURSE = ("VCP", "شيك أوت")
LOCAL = {"us": os.path.join(ROOT, "bt", "hist_us"), "sa": os.path.join(ROOT, "bt", "hist")}


def load_local(market, sym):
    p = os.path.join(LOCAL[market], f"{sym}.csv")
    if not os.path.exists(p): return None
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    return [(r["date"][:10], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), float(r["volume"] or 0)) for r in rows]


def fetch_tv(tv, tvd, sym, exs):
    for ex in exs:
        for _ in range(2):
            try:
                d = tv.get_hist(sym, ex, tvd.Interval.in_daily, n_bars=420)
                if d is not None and len(d) > 60:
                    d.index = d.index.normalize()
                    return [(i.strftime("%Y-%m-%d"), float(r.open), float(r.high), float(r.low), float(r.close), float(r.volume))
                            for i, r in d.iterrows()], ex
            except Exception:
                pass
            time.sleep(0.8)
    return None, None


def get_bars(market, syms, index, local_only):
    exs = ["TADAWUL"] if market == "sa" else ["NASDAQ", "NYSE", "AMEX"]
    tv = tvd = None
    if not local_only:
        try:
            import tvDatafeed as tvd
            tv = tvd.TvDatafeed()
        except Exception as e:
            print("tvDatafeed غير متاح:", e)
    bars, src = {}, {}
    for s in syms + [index[1]]:
        b = None
        if tv:
            b, ex = fetch_tv(tv, tvd, s, [index[0]] if s == index[1] else exs)
            if b: src[s] = f"tradingview:{ex}"
            time.sleep(0.15)
        if not b:
            b = load_local(market, s)
            if b: src[s] = "local:bt"
        if b: bars[s] = b
    return bars, src


def entry_event(shape, c, h):
    return V2.stage2_entry(shape, c[-1], h[-2] if len(h) > 1 else None)


def outcome(bars, i, entry, stop):
    R = entry - stop
    if R <= 0: return "غير صالح", None
    tgt = entry + 2 * R
    for j in range(i + 1, len(bars)):
        lo, hi = bars[j][3], bars[j][2]
        if lo <= stop: return "وقف", bars[j][0]
        if hi >= tgt: return "2R", bars[j][0]
    return "مفتوحة", None


def run_market(market, cfg, n_sessions, end, local_only):
    syms = cfg["symbols"]
    bars, src = get_bars(market, syms, cfg["index"], local_only)
    idx = bars.get(cfg["index"][1])
    if not idx: return {"error": "لا شموع للمؤشر"}
    last_common = min(end, idx[-1][0])
    sessions = [b[0] for b in idx if b[0] <= last_common][-n_sessions:]
    eye = cfg.get("eye", {})
    grid = []          # صف لكل (جلسة، سهم)
    events = {"v1": {}, "v2": {}}
    for s in syms:
        B = bars.get(s)
        if not B: continue
        dates = [b[0] for b in B]
        for D in sessions:
            if D not in dates: continue
            i = dates.index(D)
            sub = B[:i + 1]
            if len(sub) < 61: continue
            o, h, l, c, v = ([b[k] for b in sub] for k in (1, 2, 3, 4, 5))
            a = V1.detect(o, h, l, c, v)
            b1 = V2.stage1_shape(o, h, l, c, v)
            b3 = V2.stage3_risk(b1)
            e1 = entry_event(a, c, h)["entry"] if a.get("shape") in COURSE else False
            e2 = entry_event(b1, c, h)
            row = {"date": D, "sym": s, "close": c[-1],
                   "v1": a.get("shape"), "v1_pivot": a.get("pivot"), "v1_stop": a.get("stop"), "v1_note": a.get("note", ""),
                   "v2": b1.get("shape"), "v2_pivot": b1.get("pivot"), "v2_stop": b1.get("stop"), "v2_note": b1.get("note", ""),
                   "v2_depths": b1.get("depths"), "v2_stop_pct": b3["stop_pct"], "v2_risk_ok": b3["accepted"],
                   "v1_entry": e1, "v2_entry": e2["entry"], "v2_entry_why": e2["why"]}
            if D in eye: row["eye"] = eye[D].get(s) or "لا شكل"
            grid.append(row)
            for ver, shp, ent in (("v1", a, e1), ("v2", b1, e2["entry"])):
                if not ent: continue
                key = (s, round(shp["pivot"], 4))
                if key in events[ver]: continue
                res, when = outcome(B, i, c[-1], shp["stop"])
                sp = round((c[-1] - shp["stop"]) / c[-1] * 100, 1)
                events[ver][key] = {"sym": s, "date": D, "shape": shp["shape"], "pivot": shp["pivot"], "stop": shp["stop"],
                                    "entry_close": c[-1], "stop_pct_from_close": sp,
                                    "stop_pct_from_pivot": round((shp["pivot"] - shp["stop"]) / shp["pivot"] * 100, 1),
                                    "risk_ok": (shp["pivot"] - shp["stop"]) / shp["pivot"] <= V1.MAX_STOP,
                                    "result": res, "result_date": when}
    return {"sessions": sessions, "last_bar": last_common, "symbols_requested": len(syms),
            "symbols_with_bars": sum(1 for s in syms if s in bars), "sources": Counter(src.get(s, "none") for s in syms),
            "grid": grid, "events": {k: list(v.values()) for k, v in events.items()}}


def why_changed(r):
    """سبب اختلاف تصنيف v1 عن v2 لنفس (السهم، الجلسة): يُستخرج من نتيجة v2 فقط (الفرقان الوحيدان بين النسختين)."""
    if r["v2"] in COURSE and r["v1"] not in COURSE:
        two = r["v2"] == "VCP" and r["v2_depths"] and len(r["v2_depths"]) == 2
        hi = r["v2_risk_ok"] is False
        if two and hi: return "انكماشان فقط + الوقف فوق 8%"
        if two: return "انكماشان فقط (v1 يشترط 3)"
        if hi: return "الوقف فوق 8% (v1 يرفض الشكل كله)"
        return "أخرى"
    if r["v1"] in COURSE and r["v2"] in COURSE: return f"اختلاف نوع الشكل ({r['v1']}→{r['v2']}): v1 رفض VCP بسبب الوقف فوجد شيك أوت"
    return "أخرى"


def pct(a, b): return f"{a / b * 100:.0f}%" if b else "-"


def report_market(m, R):
    name = {"us": "الأمريكي (أسهم بطاقات اللابتوب)", "sa": "السعودي (أسهم البطاقات)", "sa_all": "السعودي (السوق كاملاً)"}.get(m, m)
    G = R["grid"]
    L = [f"## السوق {name}", "",
         f"- الجلسات: {len(R['sessions'])} ({R['sessions'][0]} → {R['sessions'][-1]})، آخر شمعة {R['last_bar']}",
         f"- الأسهم: {R['symbols_with_bars']} من {R['symbols_requested']} لها شموع؛ مصدر الشموع: {dict(R['sources'])}",
         f"- نقاط الفحص (سهم × جلسة): {len(G)}", ""]
    # 1) اكتشاف الشكل
    v1s = [r for r in G if r["v1"] in COURSE]; v2s = [r for r in G if r["v2"] in COURSE]
    v2a = [r for r in v2s if r["v2_risk_ok"]]
    L += ["### 1. المرحلة 1: اكتشاف الشكل (كل نقاط الفحص)", "",
          "| | v1 (الإنتاج) | v2 المرحلة 1 | v2 المرحلة 1 + 3 (وقف ≤8%) |", "|---|---|---|---|",
          f"| نقاط فيها شكل من الكورس | {len(v1s)} | {len(v2s)} | {len(v2a)} |",
          f"| أسهم مختلفة | {len({r['sym'] for r in v1s})} | {len({r['sym'] for r in v2s})} | {len({r['sym'] for r in v2a})} |",
          f"| VCP / شيك أوت | {sum(r['v1']=='VCP' for r in v1s)} / {sum(r['v1']=='شيك أوت' for r in v1s)} | {sum(r['v2']=='VCP' for r in v2s)} / {sum(r['v2']=='شيك أوت' for r in v2s)} | {sum(r['v2']=='VCP' for r in v2a)} / {sum(r['v2']=='شيك أوت' for r in v2a)} |", ""]
    # 2) الاتفاق مع العين
    E = [r for r in G if "eye" in r]
    if E:
        L += [f"### 2. الاتفاق مع قراءة اللابتوب ({len({r['date'] for r in E})} جلسات فيها قراءة، {len(E)} نقطة)", "",
              "القراءة المرجعية = عمود الشكل في بطاقة اللابتوب الأمريكية (VCP أو شيك أوت = شكل). بطاقة اللابتوب تسجّل الشكل حتى لو كان وقفه فوق 8%، لذا المقارنة الأعدل هي مع المرحلة 1.", "",
              "| | v1 | v2 المرحلة 1 | v2 المرحلة 1+3 |", "|---|---|---|---|"]
        stats = {}
        for lab, f in (("v1", lambda r: r["v1"] in COURSE), ("v2", lambda r: r["v2"] in COURSE), ("v2a", lambda r: r["v2"] in COURSE and r["v2_risk_ok"])):
            eyeS = lambda r: r["eye"] in COURSE
            tp = sum(f(r) and eyeS(r) for r in E); fp = sum(f(r) and not eyeS(r) for r in E)
            fn = sum(not f(r) and eyeS(r) for r in E); tn = len(E) - tp - fp - fn
            exact = sum(f(r) and eyeS(r) and (r["v1"] if lab == "v1" else r["v2"]) == r["eye"] for r in E)
            stats[lab] = (tp, fp, fn, tn, exact)
        row = lambda t, k: f"| {t} | " + " | ".join(str(stats[x][k]) for x in ("v1", "v2", "v2a")) + " |"
        L += [row("اتفاق: شكل عند الاثنين (TP)", 0), row("منه نفس نوع الشكل", 4), row("الكاشف رأى شكلاً والعين لا (FP)", 1),
              row("العين رأت شكلاً والكاشف لا (FN = فرصة فاتت الكاشف)", 2), row("اتفاق: لا شكل عند الاثنين (TN)", 3),
              "| الاتفاق الكلي | " + " | ".join(pct(stats[x][0] + stats[x][3], len(E)) for x in ("v1", "v2", "v2a")) + " |",
              "| الدقة (TP ÷ ما رآه الكاشف) | " + " | ".join(pct(stats[x][0], stats[x][0] + stats[x][1]) for x in ("v1", "v2", "v2a")) + " |",
              "| الاستدعاء (TP ÷ ما رأته العين) | " + " | ".join(pct(stats[x][0], stats[x][0] + stats[x][2]) for x in ("v1", "v2", "v2a")) + " |", ""]
        fnl = [r for r in E if r["eye"] in COURSE and r["v2"] not in COURSE]
        L += [f"أشكال رأتها العين وفاتت v2 أيضاً ({len(fnl)}): " + "، ".join(f"{r['sym']} {r['date'][5:]} ({r['eye']})" for r in fnl[:40]), ""]
    else:
        L += ["### 2. الاتفاق مع قراءة اللابتوب", "", "غير ممكن: بطاقات اللابتوب السعودية لا تحتوي عمود شكل (0 من 18 بطاقة)، فلا قراءة عين مسجّلة للمقارنة.", ""]
    # 3) فصل المراحل + 4) المقبول بعد 8%
    ev1, ev2 = R["events"]["v1"], R["events"]["v2"]
    ev2a = [e for e in ev2 if e["risk_ok"]]
    def res(evs):
        c = Counter(e["result"] for e in evs); return c.get("2R", 0), c.get("وقف", 0), c.get("مفتوحة", 0)
    L += ["### 3–4. فصل المراحل الثلاث وعدد الفرص المقبولة بعد حد 8%", "",
          "| المرحلة | v1 | v2 |", "|---|---|---|",
          f"| 1. اكتشاف شكل (نقاط فحص) | {len(v1s)} | {len(v2s)} |",
          f"| 2. تحقق شرط الدخول (أحداث فريدة) | {len(ev1)} | {len(ev2)} |",
          f"| 3. منها قبول المخاطرة (وقف ≤8%) | {len(ev1)} (مدمج في الشكل) | **{len(ev2a)}** |",
          f"| منها مرفوضة لأن الوقف فوق 8% | 0 (لا تظهر أصلاً) | {len(ev2) - len(ev2a)} |", ""]
    # 6) النتائج بعد الدخول = التنبيهات الكاذبة
    a1, a2, a2a = res(ev1), res(ev2), res(ev2a)
    ev2r = [e for e in ev2 if not e["risk_ok"]]; a2r = res(ev2r)
    L += ["### 6. النتيجة بعد الدخول (التنبيه الكاذب = ضرب الوقف قبل 2R)", "",
          "| المجموعة | أحداث | بلغت 2R | ضربت الوقف (كاذب) | مفتوحة |", "|---|---|---|---|---|",
          f"| v1 | {len(ev1)} | {a1[0]} | {a1[1]} | {a1[2]} |",
          f"| v2 مقبولة المخاطرة (التي كانت ستُنبَّه لو طُبّقت المرحلة 3) | {len(ev2a)} | {a2a[0]} | {a2a[1]} | {a2a[2]} |",
          f"| v2 مرفوضة المخاطرة (كانت ستصبح تنبيهات لو لم تُطبَّق المرحلة 3) | {len(ev2r)} | {a2r[0]} | {a2r[1]} | {a2r[2]} |", "",
          "تفصيل أحداث الدخول:", "", "| النسخة | السهم | الجلسة | الشكل | الدخول | الوقف | الوقف% | المخاطرة | النتيجة |", "|---|---|---|---|---|---|---|---|---|"]
    for ver, evs in (("v1", ev1), ("v2", ev2)):
        for e in sorted(evs, key=lambda x: x["date"]):
            L.append(f"| {ver} | {e['sym']} | {e['date']} | {e['shape']} | {e['pivot']:g} | {e['stop']:g} | {e['stop_pct_from_pivot']}% | "
                     f"{'مقبولة' if e['risk_ok'] else 'مرفوضة'} | {e['result']}{(' ' + e['result_date']) if e['result_date'] else ''} |")
    L.append("")
    # فرص فاتت v1 وأمسكها v2 (مقبولة المخاطرة وبلغت 2R)
    k1 = {(e["sym"], e["date"]) for e in ev1}
    miss = [e for e in ev2a if (e["sym"], e["date"]) not in k1 and e["result"] == "2R"]
    bad = [e for e in ev2a if (e["sym"], e["date"]) not in k1 and e["result"] == "وقف"]
    L += [f"- فرص مقبولة المخاطرة فاتت v1 وأمسكها v2 وبلغت 2R: {len(miss)} " + ("(" + "، ".join(f"{e['sym']} {e['date'][5:]}" for e in miss) + ")" if miss else ""),
          f"- إشارات إضافية من v2 مقبولة المخاطرة ضربت الوقف: {len(bad)} " + ("(" + "، ".join(f"{e['sym']} {e['date'][5:]}" for e in bad) + ")" if bad else ""), ""]
    # 5) الأسهم التي تغيّر تصنيفها
    ch = [r for r in G if r["v1"] != r["v2"]]
    by = defaultdict(list)
    for r in ch: by[r["sym"]].append(r)
    reasons = Counter(why_changed(r) for r in ch)
    L += [f"### 5. الأسهم التي تغيّر تصنيفها بين v1 وv2 ({len(by)} سهماً، {len(ch)} نقطة فحص)", "",
          "أسباب التغيير: " + "، ".join(f"{k}: {v}" for k, v in reasons.most_common()), "",
          "| السهم | جلسات التغيّر | v1 → v2 | السبب | انكماشات v2 | وقف v2 | قراءة العين (إن وُجدت) |", "|---|---|---|---|---|---|---|"]
    for s, rs in sorted(by.items(), key=lambda x: -len(x[1])):
        r = rs[-1]
        eyes = sorted({f"{x['date'][5:]}:{x['eye']}" for x in rs if 'eye' in x})
        L.append(f"| {s} | {len(rs)} ({rs[0]['date'][5:]}…{rs[-1]['date'][5:]}) | {r['v1']} → {r['v2']} | {why_changed(r)} | "
                 f"{r['v2_depths'] or '-'} | {r['v2_stop_pct']}% | {'، '.join(eyes) or '-'} |")
    L.append("")
    return L, {"v1_shape_points": len(v1s), "v2_shape_points": len(v2s), "v2_accepted_points": len(v2a),
               "v1_events": len(ev1), "v2_events": len(ev2), "v2_events_accepted": len(ev2a),
               "v1_res": a1, "v2a_res": a2a, "v2r_res": a2r, "changed_syms": len(by), "miss_won": len(miss), "extra_stopped": len(bad),
               "eye": stats if E else None}


def main():
    local_only = "--local" in sys.argv
    cfg = json.load(open(os.path.join(OUT, "history_input.json"), encoding="utf-8"))
    n, end = cfg["n_sessions"], cfg["end"]
    out, L, summ = {}, [], {}
    for m, mc in cfg["markets"].items():
        out[m] = run_market(mc.get("type", m), mc, n, end, local_only)
    tag = max(out[m].get("last_bar", "") for m in out)
    L = [f"# اختبار تاريخي للكاشف: v1 مقابل v2 مقابل قراءة اللابتوب — حتى {tag}", "",
         "> قراءة فقط. الإنتاج ومستويات التنبيه لم تتغير. لا قواعد جديدة.",
         "> v2 = الفرقان الموافَق عليهما مبدئياً فقط: انكماشان بدل ثلاثة، وفصل شرط الوقف 8% عن الشكل (المرحلة 3). حد 8% نفسه بلا تغيير.",
         "> اصطلاحات القياس (الدخول = إغلاق يوم الإشارة، الهدف 2R، الوقف قبل الهدف = تنبيه كاذب) أدوات قياس وليست قواعد.", ""]
    for m in out:
        if "error" in out[m]: L += [f"## {m}: {out[m]['error']}", ""]; continue
        part, summ[m] = report_market(m, out[m]); L += part
    open(os.path.join(OUT, f"history_{tag}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump({"summary": summ, **{m: {k: v for k, v in out[m].items()} for m in out}},
              open(os.path.join(OUT, f"history_{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0, default=list)
    print("\n".join(L))


if __name__ == "__main__":
    main()
