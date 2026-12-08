import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import alert_guard as G
import sync_card as sc

D = dt.date.fromisoformat


def test_last_session_sa_and_us():
    assert G.last_session(D("2026-12-09"), "sa") == D("2026-12-08")   # الأربعاء ← الثلاثاء
    assert G.last_session(D("2026-12-06"), "sa") == D("2026-12-03")   # الأحد ← الخميس
    assert G.last_session(D("2026-12-07"), "us") == D("2026-12-04")   # الاثنين ← الجمعة
    assert G.last_session(D("2026-12-09"), "us") == D("2026-12-08")


def test_us_card_from_dec3_is_stale_on_dec8():
    f = G.card_freshness("2026-12-03", "us", D("2026-12-08"))
    assert not f["fresh"] and "2026-12-03" in f["label"] and "ليست محدثة" in f["label"]


def test_us_card_written_after_last_session_is_fresh():
    assert G.card_freshness("2026-12-09", "us", D("2026-12-09"))["fresh"]       # بطاقة صباح الأربعاء لجلسة الثلاثاء
    assert G.card_freshness("2026-12-05", "us", D("2026-12-07"))["fresh"]       # بطاقة السبت تكفي جلسة الاثنين


def test_sa_card_same_session_fresh_older_stale():
    assert G.card_freshness("2026-12-08", "sa", D("2026-12-09"))["fresh"]
    assert not G.card_freshness("2026-12-07", "sa", D("2026-12-09"))["fresh"]
    assert not G.card_freshness(None, "sa", D("2026-12-09"))["fresh"]


def test_validate_rules():
    ok = lambda *a: G.validate(*a)[0]
    assert ok("X", {"trigger": 10.0, "stop": 9.5}, 9.8)
    assert not ok("X", {"trigger": 10.0, "stop": 10.5}, 9.8)          # الوقف فوق الدخول
    assert not ok("X", {"trigger": "10", "stop": 9.5}, 9.8)           # نص لا رقم
    assert not ok("X", {"trigger": -1, "stop": None}, 9.8)
    assert not ok("X", {"trigger": 100.0, "stop": 95.0}, 9.8)         # خطأ وحدة محتمل
    assert not ok("X", {"trigger": 10.0, "stop": 9.5}, 9.8, {"X": (10.2, 9.5)})   # لا يطابق آخر مزامنة
    assert ok("X", {"trigger": 10.0, "stop": 9.5}, 9.8, {"X": (10.0, 9.5)})


def test_last_written_reads_snapshot_from_sync_history():
    with tempfile.TemporaryDirectory() as r:
        card = [{"sym": "2083", "name": "مرافق", "group": "مرشح", "trigger": 49.82, "stop": 47.8, "status": "اقتراب"}]
        sc.sync("sa", card, "2026-12-08", "claude/out/x", "laptop", root=r)
        lv, d = G.last_written(os.path.join(r, "sa", "card_history.jsonl"))
        assert d == "2026-12-08" and lv == {"2083": (49.82, 47.8)}
        cur = json.load(open(os.path.join(r, "sa", "card.json"), encoding="utf-8"))
        assert G.validate("2083", cur["rows"][0], 49.2, lv)[0]


def test_last_written_missing_history():
    assert G.last_written("/nonexistent/x.jsonl") == (None, None)


def test_record_delivery():
    st = {}
    G.record_delivery(st, "telegram", True, "HTTP 200 message_id 5", "2026-12-09T07:00:00Z")
    G.record_delivery(st, "telegram", False, "غير مهيأ", "2026-12-09T07:15:00Z")
    assert [d["ok"] for d in st["delivery"]] == [True, False]
