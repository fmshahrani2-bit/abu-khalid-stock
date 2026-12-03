"""وحدة Theme Recovery Watchlist (طلب المستخدم 2026-12-03، المواصفات الملصقة). مستقلة تماماً: لا تقرأها nominate.py ولا bt_2026.py.
قائمة مراقبة فقط — لا إشارة شراء في أي مرحلة.

مصدر المعايير:
  [المواصفات الملصقة، استكشافية وليست قواعد منسوبة إلى أبو خالد] شركة كبيرة، هبوط ≥ 30% من القمة، تسجيل موقع السعر من 50/100/200،
  الحجم مقابل متوسط 20 جلسة، القطاع والثيم، المراحل الخمس.
  [أبو خالد/الكورس] فكرة القائمة: "قائمة مبنية على الثيم للمستقبل… راقبها حتى يحين الوقت" (18752)؛ المرحلة الثانية = فوق متوسط 30 أسبوعاً
  الصاعد (S16)؛ حجم الاختراق 1.5× للأمريكي و1.25× للسعودي (S18-11) يُستخدم حداً لتنبيه "حجم ملحوظ".
  [تعريف آلي معلن] "كبيرة" = أعلى 30% قيمة سوقية في السوق؛ "بناء قاعدة" = لا قاع جديد منذ الاكتشاف خلال آخر 20 جلسة؛ ميل متوسط 30 أسبوعاً = مقارنة بقيمته قبل 5 جلسات.
"""
import pandas as pd

STAGES = ["Discovered", "Monitoring", "Base Formation", "Recovery Evidence", "Ready for Review"]
AR = {"Discovered": "اكتُشف", "Monitoring": "مراقبة", "Base Formation": "بناء قاعدة", "Recovery Evidence": "أدلة تعافٍ", "Ready for Review": "جاهز للدراسة"}
DD_MIN = -30.0       # المواصفات الملصقة
MCAP_PCT = 70        # تعريف آلي لـ"كبيرة"
BASE_WIN = 20        # تعريف آلي
VOLX = {"us": 1.5, "sa": 1.25}   # S18-11


def indicators(d):
    """d: open/high/low/close/volume يومي. يضيف الأعمدة اللازمة."""
    c = d.close
    x = d.copy()
    for n in (50, 100, 150, 200): x[f"sma{n}"] = c.rolling(n).mean()
    x["high52"] = d.high.rolling(250, min_periods=120).max()
    x["dd"] = (c / x.high52 - 1) * 100
    x["relvol20"] = d.volume / d.volume.rolling(20).mean()
    x["stage2"] = (c > x.sma150) & (c > x.sma200) & (x.sma150 > x.sma150.shift(5))
    return x


def stage_at(x, i, i0):
    """مرحلة السهم في الجلسة i بعد اكتشافه في الجلسة i0 (بيانات حتى i فقط)."""
    if i == i0: return "Discovered"
    r = x.iloc[i]
    if bool(r.stage2): return "Ready for Review"
    if r.close > r.sma50: return "Recovery Evidence"
    low_since = x.low.iloc[i0:i + 1].min()
    if i - i0 >= BASE_WIN and x.low.iloc[i - BASE_WIN + 1:i + 1].min() > low_since: return "Base Formation"
    return "Monitoring"


def alerts(x, i, prev_stage, stage, market):
    a = []
    if prev_stage and stage != prev_stage: a.append(f"تغيّرت المرحلة: {AR.get(prev_stage, prev_stage)} ← {AR[stage]}")
    r, p = x.iloc[i], x.iloc[i - 1]
    if r.relvol20 >= VOLX[market]: a.append(f"حجم ملحوظ {r.relvol20:.1f}× متوسط 20")
    for n in (50, 100, 200):
        if r.close > r[f"sma{n}"] and p.close <= p[f"sma{n}"]: a.append(f"استعاد متوسط {n}")
        if r.close < r[f"sma{n}"] and p.close >= p[f"sma{n}"]: a.append(f"كسر متوسط {n}")
    if bool(r.stage2) and not bool(p.stage2): a.append("دخل المرحلة الثانية (فوق متوسط 30 أسبوعاً الصاعد و200)")
    return a
