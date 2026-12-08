"""تشخيص فقط (لا يغيّر الكاشف ولا أي قاعدة): يشرح لماذا قال scripts/vcp.py "لا شكل" لسهم رأت فيه العين VCP أو شيك أوت.
يعيد حساب شروط detect() نفسها خطوة بخطوة على الشموع نفسها ويذكر أول شرط فشل وكل القيم.
الشروط كما في vcp.py: VCP = 3 انكماشات فأكثر تصغر بقيعان أعلى (العد من أدنى قاع)، آخرها أقل من 10%، حجم آخر انكماش تحت متوسط 50،
القاع لم يُكسر، السعر لم يبتعد فوق نقطة الدخول أكثر من 3%، القمم داخل القاعدة، والوقف 8% أو أقل (S6)؛
شيك أوت = كسر أدنى قاع 20 جلسة بحجم 1.5× فأكثر ثم عودة فوقه خلال 3 جلسات، والوقف تحت الذيل 8% أو أقل.
الاستعمال: python scripts/vcp_explain.py <ملف شموع CSV> [آخر تاريخ YYYY-MM-DD]"""
import csv, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcp import _pivots, ALIGN_TOL, MAX_STOP


def explain(o, h, l, c, v, window=120, K=2):
    out = {"vcp": {}, "shakeout": {}}
    if len(c) < 60:
        return {"error": "أقل من 60 جلسة"}
    o, h, l, c, v = [x[-window:] for x in (o, h, l, c, v)]
    n = len(c); vavg50 = sum(v[-50:]) / 50
    piv = _pivots(h, l, K)
    if piv and piv[0][1] == "L": piv = piv[1:]
    cons = [(piv[i], piv[i + 1], (piv[i][2] - piv[i + 1][2]) / piv[i][2]) for i in range(0, len(piv) - 1, 2)
            if piv[i][1] == "H" and piv[i + 1][1] == "L"]
    V = out["vcp"]
    if not cons:
        V["fail"] = "لا انكماشات (لا قمة يتبعها قاع)"
    else:
        k = len(cons) - 1
        while k > 0 and cons[k - 1][2] > cons[k][2] and cons[k - 1][1][2] < cons[k][1][2]: k -= 1
        run = cons[k:]; d = [x[2] for x in run]; lastH, lastL, lastD = run[-1]
        top = run[0][0][2]; base_top = max(x[0][2] for x in run)
        aligned = lastH[2] >= base_top * (1 - ALIGN_TOL); entry_ref = lastH[2] if aligned else base_top
        vol_last = sum(v[lastH[0]:lastL[0] + 1]) / max(1, lastL[0] - lastH[0] + 1)
        pivot, stop = entry_ref * 1.004, lastL[2] * 0.999
        checks = [
            ("عدد الانكماشات 3 فأكثر", len(run) >= 3, f"{len(run)} انكماش {[round(x*100,1) for x in d]}"),
            ("آخر انكماش أقل من 10%", lastD < 0.10, f"{lastD*100:.1f}%"),
            ("حجم آخر انكماش تحت متوسط 50", vol_last < vavg50, f"{vol_last/vavg50:.2f}× المتوسط"),
            ("قاع آخر انكماش لم يُكسر", min(l[lastL[0]:]) >= lastL[2], f"قاع {lastL[2]:g}، أدنى بعده {min(l[lastL[0]:]):g}"),
            ("لم يبتعد فوق الدخول 3%", c[-1] <= entry_ref * 1.03, f"إغلاق {c[-1]:g}، قمة {entry_ref:g}"),
            ("القمم داخل القاعدة", all(x[0][2] <= top * 1.03 for x in run), ""),
            ("الوقف 8% أو أقل", (pivot - stop) / pivot <= MAX_STOP, f"{(pivot-stop)/pivot*100:.1f}%"),
        ]
        V.update(pivot=round(pivot, 2), stop=round(stop, 2), checks=[{"name": a, "ok": b, "value": x} for a, b, x in checks])
        bad = [a for a, b, _ in checks if not b]
        V["fail"] = "، ".join(bad) if bad else "لا شيء (VCP)"
    S = out["shakeout"]; cands = []
    for j in range(n - 15, n - 1):
        base_low = min(l[j - 20:j]) if j >= 20 else None
        if base_low and l[j] < base_low:
            vr = v[j] / vavg50
            back = [k for k in range(j, min(n, j + 4)) if c[k] > base_low]
            top = max(h[j - 20:j]); stp = (top * 1.004 - l[j] * 0.999) / (top * 1.004)
            cands.append({"day_offset": j - n + 1, "vol_x": round(vr, 2), "vol_ok": vr >= 1.5, "back_ok": bool(back),
                          "wick_held": min(l[j:]) >= l[j], "stop_pct": round(stp * 100, 1), "stop_ok": stp <= MAX_STOP})
    S["breaks"] = cands
    S["fail"] = ("لا كسر لأدنى قاع 20 جلسة في آخر 15 جلسة" if not cands else
                 "، ".join(sorted({x for c_ in cands for x, ok in (("حجم الكسر أقل من 1.5×", c_["vol_ok"]), ("لا عودة خلال 3 جلسات", c_["back_ok"]),
                                                                     ("الذيل كُسر لاحقاً", c_["wick_held"]), ("الوقف تحت الذيل فوق 8%", c_["stop_ok"])) if not ok})))
    return out


def load(path, until=None):
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if not until or r[[k for k in r if "date" in k.lower()][0]][:10] <= until]
    g = lambda *ks: [float(next(r[k] for k in ks if k in r)) for r in rows]
    return g("open", "Open"), g("high", "High"), g("low", "Low"), g("close", "Close"), g("volume", "Volume"), rows[-1][[k for k in rows[-1] if "date" in k.lower()][0]][:10]


if __name__ == "__main__":
    o, h, l, c, v, last = load(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps({"last_bar": last, **explain(o, h, l, c, v)}, ensure_ascii=False, indent=1))
