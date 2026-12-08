"""فحص حداثة بيانات الإغلاق السعودي قبل بناء أي بطاقة (المرحلة الأولى للتحويل السحابي، 2026-12-08).

قاعدة المستخدم: "لا تسمح للبيانات القديمة أو الناقصة بإنتاج بطاقة". يقرأ فقط ولا يكتب شيئاً في data/.
يفحص لجلسة معيّنة (افتراضياً: تاريخ اليوم بتوقيت الرياض):
  1. summary.json: لا أخطاء، وتاريخ تشغيله بعد إغلاق الجلسة (12:00 UTC من يوم الجلسة).
  2. كل رمز في summary.json تاريخ آخر شمعة له = يوم الجلسة.
  3. TASI_daily.csv آخر شمعة = يوم الجلسة.
  4. screen_course.json: وقته بعد الإغلاق وtasi_bars_last_date = يوم الجلسة.
  5. الإغلاق في <sym>_daily.csv يطابق summary.json لكل رمز.
المخرج: JSON في stdout {ok, session, checks:[{name, ok, detail}]}، ورمز الخروج 0 عند النجاح و1 عند الفشل.
الاستعمال: python scripts/check_fresh.py [YYYY-MM-DD]
"""
import csv, json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
CLOSE_UTC = "12:00"   # تداول يغلق 15:00 الرياض = 12:00 UTC (وقت السوق، ليس عتبة من المساعد)


def last_bar(path):
    try:
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
        return rows[-1] if rows else None
    except Exception:
        return None


def check(session):
    out = []
    add = lambda name, ok, detail="": out.append({"name": name, "ok": bool(ok), "detail": detail})
    after_close = f"{session}T{CLOSE_UTC}"
    try:
        s = json.load(open(os.path.join(D, "summary.json"), encoding="utf-8"))
    except Exception as e:
        add("summary.json موجود", False, str(e)); s = None
    if s:
        add("لا أخطاء في الجلب", not s.get("errors"), str(s.get("errors") or ""))
        add("التشغيل بعد إغلاق الجلسة", str(s.get("run_utc", "")) >= after_close, s.get("run_utc", ""))
        stale = [f"{i['sym']}:{i.get('date')}" for i in s.get("items", []) if i.get("date") != session]
        add("كل الرموز بتاريخ الجلسة", not stale, ", ".join(stale))
        bad = []
        for i in s.get("items", []):
            b = last_bar(os.path.join(D, f"{i['sym']}_daily.csv"))
            if b is None or b["datetime"][:10] != session:
                bad.append(f"{i['sym']}:bars {b['datetime'][:10] if b else 'missing'}")
            elif abs(float(b["Close"]) - float(i["close"])) > 1e-6:
                bad.append(f"{i['sym']}:close {b['Close']}≠{i['close']}")
        add("الشموع تطابق الملخص", not bad, ", ".join(bad))
        non_tv = sorted(k for k, v in (s.get("sources") or {}).items() if v != "tradingview")
        add("المصدر tradingview لكل الرموز", not non_tv, ", ".join(non_tv))
    t = last_bar(os.path.join(D, "TASI_daily.csv"))
    add("شموع تاسي بتاريخ الجلسة", t is not None and t["datetime"][:10] == session, t["datetime"][:10] if t else "missing")
    try:
        c = json.load(open(os.path.join(D, "screen_course.json"), encoding="utf-8"))
        add("الفلترة بعد الإغلاق", str(c.get("when_utc", "")) >= after_close, c.get("when_utc", ""))
        add("الفلترة على شموع الجلسة", c.get("tasi_bars_last_date") == session, str(c.get("tasi_bars_last_date")))
    except Exception as e:
        add("screen_course.json موجود", False, str(e))
    return {"ok": all(x["ok"] for x in out), "session": session, "checks": out}


def main():
    riyadh = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)
    session = sys.argv[1] if len(sys.argv) > 1 else riyadh.strftime("%Y-%m-%d")
    r = check(session)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
