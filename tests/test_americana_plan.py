"""خطة أمريكانا المعتمدة (قرار المستخدم 2026-12-02): رفع الوقف إلى التعادل 2.60 بإغلاق عند 2.88 أو فوقها (2R)، وخطوة 2.80 ملغاة.
يمنع هذا الاختبار رجوع خطوة 2.80 إلى أي مصدر تنبيه، ويتحقق من وجود 2.88 فيها."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = ["scripts/intraday_scan.py", "scripts/notify.py"]


def test_no_cancelled_280_step_in_alert_sources():
    for f in SOURCES:
        s = open(os.path.join(ROOT, f), encoding="utf-8").read()
        assert not re.search(r"(>|>=)\s*2\.8\b|(>|>=)\s*2\.80\b|فوق 2\.80", s.replace("بدل خطوة 2.80 الملغاة", "")), f


def test_288_breakeven_step_present():
    for f in SOURCES:
        s = open(os.path.join(ROOT, f), encoding="utf-8").read()
        assert ">= 2.88" in s and "2.60" in s, f
