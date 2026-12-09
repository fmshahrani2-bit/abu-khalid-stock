"""حارس التنبيهات أثناء الجلسة (المرحلة الأولى للتحويل السحابي، طلب المستخدم 2026-12-08):
"لا تسمح بإرسال تنبيهات دخول أو وقف اعتماداً على مستويات قديمة دون توضيح أنها غير محدثة"،
"إضافة فحص مستقل لصحة مستويات الدخول والوقف قبل إرسال التنبيه"،
"إضافة مراقبة تثبت وصول التنبيهات إلى Telegram، وليس فقط نجاح تشغيل السكربت".

هذا الملف لا يغيّر أي قاعدة تداول ولا أي مستوى. هو حارس بيانات فقط:
1. حداثة البطاقة: هل صُنعت مستويات الدخول والوقف بعد آخر جلسة مكتملة؟ إن لم تكن، تُرسل التنبيهات
   مع وسم واضح "مستويات قديمة من بطاقة <التاريخ>" (لا تُحجب، لأن الحجب قرار لم يتخذه المستخدم).
2. صحة المستوى (مستقل عن البطاقة): رقمان موجبان، الوقف أقل من الدخول، ومطابقة آخر كتابة في
   سجل المزامنة <market>/card_history.jsonl إن وُجد (سلسلة الحفظ)، وحارس وحدات: المستوى بين نصف السعر
   وضعفه [اختيار آلي ليس من الكورس، يكشف أخطاء التجزئة أو الوحدة فقط]. المستوى المرفوض لا يُبنى عليه تنبيه،
   ويُذكر مرة واحدة في اليوم في قسم "مستويات مرفوضة".
3. سجل التسليم: كل إرسال (تلقرام وGitHub) يُسجَّل في ملف الحالة اليومي بنتيجة الخادم: رمز HTTP،
   وok، ورقم الرسالة في تلقرام، أو سبب الفشل، أو "غير مهيأ" إن لم توجد الأسرار.
"""
import datetime as dt, json, os

UNIT_LO, UNIT_HI = 0.5, 2.0   # حارس وحدات فقط [اختيار آلي ليس من الكورس]


def last_session(today, market):
    """آخر جلسة مكتملة قبل اليوم (لا يحسب العطل الرسمية). sa: الأحد–الخميس، us: الاثنين–الجمعة."""
    days = {"sa": {6, 0, 1, 2, 3}, "us": {0, 1, 2, 3, 4}}[market]   # weekday(): الاثنين=0 … الأحد=6
    d = today - dt.timedelta(days=1)
    while d.weekday() not in days:
        d -= dt.timedelta(days=1)
    return d


def card_freshness(card_date, market, today):
    """sa: تاريخ البطاقة = يوم الجلسة نفسه، فهي حديثة إذا كانت >= آخر جلسة مكتملة.
    us: تاريخ البطاقة = يوم كتابتها بتوقيت الرياض بعد إغلاق نيويورك، فهي حديثة إذا كانت بعد آخر جلسة مكتملة."""
    try:
        cd = dt.date.fromisoformat(str(card_date)[:10])
    except Exception:
        return {"fresh": False, "card_date": card_date, "expected_after": None, "label": "⚠️ تاريخ بطاقة المستويات غير معروف"}
    ls = last_session(today, market)
    fresh = cd >= ls if market == "sa" else cd > ls
    label = "" if fresh else f"⚠️ مستويات الدخول والوقف من بطاقة {cd.isoformat()} وليست محدثة (آخر جلسة مكتملة {ls.isoformat()})"
    return {"fresh": fresh, "card_date": cd.isoformat(), "last_session": ls.isoformat(), "label": label}


def last_written(history_path):
    """لقطة آخر مستويات كُتبت في سجل المزامنة: ({sym: (trigger, stop)}، تاريخ البطاقة) أو (None، None)."""
    if not os.path.exists(history_path):
        return None, None
    last = None
    for ln in open(history_path, encoding="utf-8"):
        try:
            e = json.loads(ln)
        except Exception:
            continue
        if e.get("action") == "written" and isinstance(e.get("levels"), dict):
            last = e
    if not last:
        return None, None
    return {k: tuple(v) for k, v in last["levels"].items()}, last.get("date")


def validate(sym, row, price, written_levels=None):
    """يعيد (صالح؟، السبب). written_levels: {sym: (trigger, stop)} من الملف المعتمد إن توفر."""
    t, s = row.get("trigger"), row.get("stop")
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if not num(t) or t <= 0:
        return False, "سعر الدخول غير رقمي أو غير موجب"
    if s is not None and (not num(s) or s <= 0):
        return False, "الوقف غير رقمي أو غير موجب"
    if s is not None and s >= t:
        return False, f"الوقف {s} ليس أقل من الدخول {t}"
    if written_levels is not None and sym in written_levels and written_levels[sym] != (t, s):
        return False, f"المستوى {t}/{s} لا يطابق آخر مزامنة معتمدة {written_levels[sym]}"
    if num(price) and price > 0:
        for name, v in (("الدخول", t), ("الوقف", s)):
            if v is not None and not (price * UNIT_LO <= v <= price * UNIT_HI):
                return False, f"{name} {v} بعيد جداً عن السعر {price} (خطأ وحدة أو تجزئة محتمل)"
    return True, ""


def written_levels_from(card_json):
    """المستويات كما في الملف المعتمد نفسه، للمطابقة الذاتية حين لا يوجد سجل."""
    return {str(r.get("sym")): (r.get("trigger"), r.get("stop")) for r in card_json.get("rows", []) if r.get("trigger")}


def entry_allowed(freshness):
    """فرع تجريبي (exp/us-stale-entry-guard، 2026-12-09)، غير معتمد في الإنتاج:
    طلب المستخدم "لا تسمح باستخدام بطاقة قديمة لإصدار تنبيهات دخول جديدة".
    تنبيه الدخول من مستويات البطاقة يُحجب إذا كانت البطاقة ليست محدثة. تنبيه الوقف لا يُحجب
    (يبقى بوسم "مستوى قديم")، لأن الوقف لا يُنزَّل أبداً وتحذيره حماية لا فتح مركز.
    لا يغيّر أي قاعدة تداول ولا أي مستوى. يعيد (مسموح؟، السبب)."""
    if freshness.get("fresh"):
        return True, ""
    return False, f"حُجب تنبيه الدخول: بطاقة المستويات {freshness.get('card_date')} ليست محدثة (آخر جلسة مكتملة {freshness.get('last_session')})"


def record_delivery(state, channel, ok, detail, at):
    state.setdefault("delivery", []).append({"at": at, "channel": channel, "ok": bool(ok), "detail": str(detail)[:200]})
