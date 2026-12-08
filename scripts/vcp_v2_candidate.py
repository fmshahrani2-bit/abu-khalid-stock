"""مرشّح الكاشف v2 — للاختبار فقط، غير مستعمل في الإنتاج (قرار المستخدم 2026-12-08: "لا تعتمد أي تغيير في الإنتاج قبل عرض نتائج الاختبار").
الإنتاج يبقى scripts/vcp.py، ونسخته المحفوظة scripts/vcp_v1_baseline.py.

التعديلان الموافَق عليهما مبدئياً فقط (ولا شيء غيرهما):
1. الحد الأدنى انكماشان بدل ثلاثة. المرجع (تفريغ آلي Whisper لـ S12):
   - 15:15–15:31 "ممكن يكون على ثلاثة… أربعة… خمسة… فأخمسة هي أفضل".
   - 17:47–17:54 "في cp على ثلاثة مراحل… ثلاثة… وهذا كافي".
   - 44:30–44:55 مثال «علم»: "هذا c1، هذا c2، المنطقة هنا كانت جداً ممتازة على ساس انك تدخل".
   - 45:23–45:35 "bcp هنا سنجل دجيت بسبب c1… c2".
   الكورس لا يحدد حداً أدنى رقمياً؛ الانكماشان مقبولان في أمثلته، والأكثر أفضل. ونص مهمة الأمريكي الحية يقول:
   "Two contractions accepted by the eye are allowed (lecturer's example in lesson 12)".
2. فصل شرط الوقف 8% عن تعريف الشكل. المرحلة 1 تكتشف الشكل، والمرحلة 3 تقبل الوقف أو ترفضه.
   حد المخاطرة نفسه لم يتغير: 8% (S6 35:13–35:20).
لم يُضف كسر المتوسط إلى تعريف الشيك أوت (القرار مؤجل).

ثلاث مراحل مستقلة (طلب المستخدم: "اكتشاف نموذج ≠ تحقق شرط الدخول ≠ قبول الصفقة وفق شرط المخاطرة"):
  stage1_shape()  → VCP / شيك أوت / لا شكل + نقطة الدخول والوقف من الشكل (كل شروط v1 الأخرى كما هي)
  stage2_entry()  → هل تحقق شرط الدخول (فوق نقطة الدخول وفوق قمة أمس ولا مطاردة فوق 3%)
  stage3_risk()   → هل الوقف 8% أو أقل (قبول الصفقة وفق المخاطرة)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcp_v1_baseline import _pivots, ALIGN_TOL, MAX_STOP

MIN_CONTRACTIONS = 2      # كان 3 في v1


def stage1_shape(o, h, l, c, v, window=120, K=2):
    n = len(c)
    if n < 60: return {"shape": "لا شكل", "note": "بيانات أقل من 60 جلسة"}
    o, h, l, c, v = [x[-window:] for x in (o, h, l, c, v)]
    n = len(c)
    vavg50 = sum(v[-50:]) / 50
    res = {"shape": "لا شكل", "note": ""}
    piv = _pivots(h, l, K)
    if piv and piv[0][1] == "L": piv = piv[1:]
    cons = [(piv[i], piv[i + 1], (piv[i][2] - piv[i + 1][2]) / piv[i][2]) for i in range(0, len(piv) - 1, 2)
            if piv[i][1] == "H" and piv[i + 1][1] == "L"]
    if cons:
        k = len(cons) - 1
        while k > 0 and cons[k - 1][2] > cons[k][2] and cons[k - 1][1][2] < cons[k][1][2]: k -= 1
        run = cons[k:]
        d = [x[2] for x in run]
        lastH, lastL, lastD = run[-1]
        top = run[0][0][2]
        base_top = max(x[0][2] for x in run)
        aligned = lastH[2] >= base_top * (1 - ALIGN_TOL)
        entry_ref = lastH[2] if aligned else base_top
        vol_last = sum(v[lastH[0]:lastL[0] + 1]) / max(1, lastL[0] - lastH[0] + 1)
        intact = min(l[lastL[0]:]) >= lastL[2]
        not_far = c[-1] <= entry_ref * 1.03
        under_top = all(x[0][2] <= top * 1.03 for x in run)
        res["note"] = f"آخر سلسلة انكماشات {[round(x*100,1) for x in d]}"
        pivot, stop = entry_ref * 1.004, lastL[2] * 0.999
        # الفرق عن v1: لا شرط وقف هنا، والحد الأدنى MIN_CONTRACTIONS
        if len(run) >= MIN_CONTRACTIONS and lastD < 0.10 and vol_last < vavg50 and intact and not_far and under_top:
            return {"shape": "VCP", "pivot": round(pivot, 4), "stop": round(stop, 4), "base_top": round(base_top, 4),
                    "aligned": aligned, "depths": [round(x * 100, 1) for x in d], "note": f"{len(d)} انكماشات، آخرها {lastD*100:.1f}%"}
    for j in range(n - 15, n - 1):
        base_low = min(l[j - 20:j]) if j >= 20 else None
        if base_low and l[j] < base_low and v[j] >= 1.5 * vavg50:
            back = [k for k in range(j, min(n, j + 4)) if c[k] > base_low]
            top = max(h[j - 20:j])
            # الفرق عن v1: لا شرط وقف هنا (ينتقل إلى المرحلة 3)
            if back and min(l[j:]) >= l[j]:
                return {"shape": "شيك أوت", "pivot": round(top * 1.004, 4), "stop": round(l[j] * 0.999, 4),
                        "note": f"كسر {base_low:g} بحجم {v[j]/vavg50:.1f}× ثم عاد"}
    return res


def stage2_entry(shape, close, prev_high):
    """شرط الدخول من الكورس (بلا تغيير): شكل من الكورس، الإغلاق فوق نقطة الدخول وفوق قمة أمس، ولا مطاردة فوق 3%."""
    if shape.get("shape") not in ("VCP", "شيك أوت"): return {"entry": False, "why": "لا شكل"}
    p = shape["pivot"]
    if close <= p: return {"entry": False, "why": "تحت نقطة الدخول"}
    if prev_high is not None and close <= prev_high: return {"entry": False, "why": "لم يتجاوز قمة أمس"}
    if close > p * 1.03: return {"entry": False, "why": "مطاردة: أكثر من 3% فوق نقطة الدخول"}
    return {"entry": True, "why": ""}


def stage3_risk(shape):
    """قبول الصفقة وفق المخاطرة (بلا تغيير في الحد): الوقف 8% أو أقل من نقطة الدخول."""
    if shape.get("shape") not in ("VCP", "شيك أوت"): return {"accepted": None, "stop_pct": None}
    sp = (shape["pivot"] - shape["stop"]) / shape["pivot"]
    return {"accepted": sp <= MAX_STOP, "stop_pct": round(sp * 100, 1)}
