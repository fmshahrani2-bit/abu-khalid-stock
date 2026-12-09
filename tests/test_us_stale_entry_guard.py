"""فرع تجريبي exp/us-stale-entry-guard (2026-12-09): لا تنبيه دخول أمريكي من بطاقة مستويات قديمة.
غير مدموج في main وغير معتمد؛ القرار للمستخدم بعد عرض النتائج."""
import datetime as dt, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import alert_guard as G

D = dt.date.fromisoformat


def test_fresh_card_allows_entry():
    fr = G.card_freshness("2026-12-09", "us", D("2026-12-09"))
    assert G.entry_allowed(fr) == (True, "")


def test_stale_card_blocks_entry_with_reason():
    fr = G.card_freshness("2026-12-03", "us", D("2026-12-08"))
    ok, why = G.entry_allowed(fr)
    assert not ok and "2026-12-03" in why and "حُجب تنبيه الدخول" in why


def test_unknown_card_date_blocks_entry():
    ok, _ = G.entry_allowed(G.card_freshness(None, "us", D("2026-12-09")))
    assert not ok


def test_replay_2026_12_08_entry_alerts_would_be_blocked():
    """إعادة تشغيل حالة 2026-12-08 الفعلية: البطاقة 12-03، وأُرسل تنبيه دخول CVLT. تحت الحارس يُحجب."""
    st = json.load(open(os.path.join(ROOT, "data", "intraday_us", "2026-12-08.json"), encoding="utf-8"))
    card = st["guard"]["card"]
    assert card["card_date"] == "2026-12-03" and card["fresh"] is False
    sent_entries = [k for k in st["sent"] if k.endswith("|trigger")]
    assert sent_entries == ["CVLT|trigger"]
    fr = G.card_freshness(card["card_date"], "us", D("2026-12-08"))
    assert not G.entry_allowed(fr)[0]           # كل تنبيه دخول ذلك اليوم كان سيُحجب
    sent_stops = [k for k in st["sent"] if k.endswith("|stop")]
    assert len(sent_stops) == 4                 # تنبيهات الوقف تبقى (بوسم مستوى قديم)


def test_scan_calls_guard_before_card_entry_alert():
    src = open(os.path.join(ROOT, "scripts", "intraday_us.py"), encoding="utf-8").read()
    i_guard = src.find("G.entry_allowed(FR)")
    i_alert = src.find('alert(s, "trigger"')
    assert 0 < i_guard < i_alert
    assert re.search(r'alert\(s, "stop"', src)  # الوقف غير محجوب
