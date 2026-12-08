"""اختبار مقارن للكاشف: v1 (الإنتاج، scripts/vcp_v1_baseline.py) مقابل v2 المرشّح (scripts/vcp_v2_candidate.py)
على مجموعة بيانات تاريخية واحدة (طلب المستخدم 2026-12-08). قراءة فقط: لا يغيّر الإنتاج ولا أي قاعدة.
المدخل: analysis/vcp_ab/<label>_input.json = [{market, sym, end, laptop_shape?}]
المخرج: analysis/vcp_ab/<label>.json و<label>.md
الاستعمال: python scripts/vcp_ab_test.py <label>"""
import json, os, sys, time
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vcp_v1_baseline as V1
import vcp_v2_candidate as V2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis", "vcp_ab")
COURSE = ("VCP", "شيك أوت")


def fetch(tv, tvd, sym, market):
    exs = ["TADAWUL"] if market == "sa" else ["NASDAQ", "NYSE", "AMEX"]
    for ex in exs:
        for _ in range(2):
            try:
                d = tv.get_hist(sym, ex, tvd.Interval.in_daily, n_bars=320)
                if d is not None and len(d) > 60: return d, ex
            except Exception:
                pass
            time.sleep(0.8)
    return None, None


def main():
    label = sys.argv[1]
    items = json.load(open(os.path.join(OUT, f"{label}_input.json"), encoding="utf-8"))
    import tvDatafeed as tvd
    tv = tvd.TvDatafeed()
    rows = []
    for it in items:
        d, ex = fetch(tv, tvd, it["sym"], it["market"])
        if d is None:
            rows.append({**it, "error": "لا شموع"}); continue
        d.index = d.index.normalize()
        d = d[d.index.strftime("%Y-%m-%d") <= it["end"]]
        if len(d) < 61:
            rows.append({**it, "error": f"شموع قليلة حتى {it['end']}"}); continue
        o, h, l, c, v = (d[x].tolist() for x in ("open", "high", "low", "close", "volume"))
        a = V1.detect(o, h, l, c, v)
        b1 = V2.stage1_shape(o, h, l, c, v)
        b2 = V2.stage2_entry(b1, c[-1], h[-2])
        b3 = V2.stage3_risk(b1)
        a_entry = V2.stage2_entry(a, c[-1], h[-2])["entry"] if a.get("shape") in COURSE else False
        rows.append({**it, "exchange": ex, "last_bar": d.index[-1].strftime("%Y-%m-%d"), "close": c[-1],
                     "v1_shape": a.get("shape"), "v1_note": a.get("note"), "v1_pivot": a.get("pivot"), "v1_stop": a.get("stop"), "v1_entry": a_entry,
                     "v2_shape": b1.get("shape"), "v2_note": b1.get("note"), "v2_pivot": b1.get("pivot"), "v2_stop": b1.get("stop"),
                     "v2_entry": b2["entry"], "v2_entry_why": b2["why"], "v2_risk_ok": b3["accepted"], "v2_stop_pct": b3["stop_pct"]})
        time.sleep(0.2)
    os.makedirs(OUT, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT, f"{label}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = [r for r in rows if "error" not in r]
    L = [f"# اختبار الكاشف v1 مقابل v2 المرشّح — {label}", "",
         "> قراءة فقط. الإنتاج لم يتغير. v2 = انكماشان بدل ثلاثة + شرط الوقف 8% منفصل عن الشكل (المرحلة 3). حد 8% نفسه بلا تغيير.", "",
         f"الأسهم: {len(rows)} (بلا بيانات: {len(rows) - len(ok)})", ""]
    for m in ("us", "sa"):
        R = [r for r in ok if r["market"] == m]
        if not R: continue
        v1s = sum(r["v1_shape"] in COURSE for r in R); v2s = sum(r["v2_shape"] in COURSE for r in R)
        v2acc = sum(r["v2_shape"] in COURSE and r["v2_risk_ok"] for r in R)
        v1e = sum(r["v1_entry"] for r in R); v2e = sum(r["v2_entry"] for r in R); v2ea = sum(r["v2_entry"] and r["v2_risk_ok"] for r in R)
        L += [f"## {'الأمريكي' if m == 'us' else 'السعودي'} ({len(R)} سهماً، آخر شمعة {R[0]['end']})", "",
              "| المقياس | v1 | v2 |", "|---|---|---|",
              f"| المرحلة 1: شكل من الكورس (VCP/شيك أوت) | {v1s} | {v2s} |",
              f"| المرحلة 3: منها وقفه 8% أو أقل | {v1s} (v1 يشترطه في الشكل) | {v2acc} |",
              f"| المرحلة 2: تحقق شرط الدخول في يوم الاختبار | {v1e} | {v2e} (منها مقبول المخاطرة {v2ea}) |",
              f"| تفصيل الشكل | {dict(Counter(r['v1_shape'] for r in R))} | {dict(Counter(r['v2_shape'] for r in R))} |", ""]
        if m == "us" and any(r.get("laptop_shape") for r in R):
            lap = lambda r: r.get("laptop_shape") or "لا شكل"
            agree1 = sum((lap(r) in COURSE) == (r["v1_shape"] in COURSE) for r in R)
            agree2 = sum((lap(r) in COURSE) == (r["v2_shape"] in COURSE) for r in R)
            L += [f"اتفاق وجود شكل من الكورس مع عين اللابتوب: v1 {agree1}/{len(R)}، v2 {agree2}/{len(R)}", ""]
        ch = [r for r in R if r["v1_shape"] != r["v2_shape"]]
        L += [f"### الأسهم التي تغيّر تصنيفها ({len(ch)})", "",
              "| السهم | v1 | v2 | انكماشات v2 | وقف v2 | المخاطرة | شرط الدخول | عين اللابتوب |", "|---|---|---|---|---|---|---|---|"]
        for r in ch:
            L.append(f"| {r['sym']} | {r['v1_shape']} | {r['v2_shape']} | {r.get('v2_note','')} | {r.get('v2_stop_pct')}% | "
                     f"{'مقبول' if r['v2_risk_ok'] else 'مرفوض (فوق 8%)'} | {'نعم' if r['v2_entry'] else 'لا: ' + r['v2_entry_why']} | {r.get('laptop_shape') or '-'} |")
        L.append("")
    L += ["## الأثر على التنبيهات", "",
          "- تنبيه \"تجاوز سعر الدخول\" لأسهم البطاقة يشترط أن يكون شكل السهم في البطاقة VCP أو شيك أوت.",
          "- تنبيه \"اخترق قمة آخر انكماش\" يعمل من الكاشف مباشرة لأسهم ليست في البطاقة.",
          "- مع v2 يزيد عدد الأسهم ذات الشكل. **إن لم تُطبَّق المرحلة 3 قبل التنبيه** ستصل تنبيهات لأسهم وقفها فوق 8%، وهي غير مقبولة وفق المخاطرة. المقترح عند الاعتماد: لا تنبيه دخول إلا بعد المرحلتين 1 و3، أو يُرسل التنبيه موسوماً \"الوقف X% فوق 8%: غير مقبول وفق المخاطرة\". قرار المستخدم.", ""]
    open(os.path.join(OUT, f"{label}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
