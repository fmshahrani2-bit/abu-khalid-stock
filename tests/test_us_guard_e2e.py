"""اختبار تشغيلي للفرع exp/us-stale-entry-guard (قرار المستخدم 2026-12-09):
يشغّل scripts/intraday_us.py الحقيقي كاملاً، بوقت مجمّد داخل جلسة نيويورك (2026-12-08 15:00)،
وبيانات ماسح محاكاة، وكاشف محاكى، وبلا أي إرسال (لا أسرار تلقرام ولا GitHub). يثبت الحالات الست:
1 بطاقة حديثة تسمح بالدخول؛ 2 بطاقة قديمة تمنعه؛ 3 تنبيه الوقف يستمر مع بطاقة قديمة؛ 4 غياب البطاقة يمنع الدخول؛
5 فشل قراءة التاريخ (أو تلف الملف) يمنع الدخول؛ 6 لا تنبيه مكرر. وأن تنبيه الكاشف اليومي المستقل عن البطاقة لا يُحجب.
البيانات وهمية للاختبار فقط، وليست أسعاراً حقيقية."""
import io, json, os, runpy, shutil, sys, types, contextlib, unittest
try:
    import pytest
except ImportError:  # سير daily_data يشغّل unittest بلا pytest: يُتخطى الاختبار ولا يوقف الفلترة (إصلاح 2026-12-09)
    raise unittest.SkipTest("pytest غير مثبت في هذا التشغيل")
import requests

freezegun = pytest.importorskip("freezegun")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAN = "https://scanner.tradingview.com/america/scan"
COLS = ["name", "description", "exchange", "close", "change", "Perf.1M", "Perf.3M", "Perf.Y", "SMA20", "SMA50", "SMA200",
        "SMA30|1W", "price_52_week_high", "total_revenue_yoy_growth_fq", "earnings_release_next_date", "relative_volume_intraday|5"]


def _row(name, close, change):
    v = {"name": name, "description": name, "exchange": "NASDAQ", "close": close, "change": change, "Perf.1M": 1, "Perf.3M": 1,
         "Perf.Y": 30, "SMA20": close, "SMA50": close, "SMA200": close, "SMA30|1W": close, "price_52_week_high": close * 1.2,
         "total_revenue_yoy_growth_fq": 10, "earnings_release_next_date": None, "relative_volume_intraday|5": 1.6}
    return {"d": [v[c] for c in COLS]}


ROWS = {
    "CVLT": _row("CVLT", 176.0, 1.0),    # إغلاق أمس ≈174.26 < الدخول 174.95 < 176: عبور دخول، وليس مطاردة
    "PNR": _row("PNR", 69.0, -2.0),      # إغلاق أمس ≈70.41 ≥ الوقف 69.72 > 69: عبور وقف
    "XYZ": _row("XYZ", 50.5, 2.0),       # ليس في البطاقة: تنبيه الكاشف اليومي فقط (قمة 50.0)
}
CARD_ROWS = [
    {"sym": "CVLT", "group": "مرشح", "trigger": 174.95, "stop": 135.05, "status": "تحت المراقبة", "shape": "شيك أوت"},
    {"sym": "PNR", "group": "ذكره المحاضر", "trigger": 78.27, "stop": 69.72, "status": "تحت المراقبة", "shape": "VCP"},
]


class _Resp:
    def __init__(self, j): self._j, self.status_code, self.ok = j, 200, True
    def json(self): return self._j
    def raise_for_status(self): pass


def _fake_post(url, json=None, timeout=None, **kw):
    if url != SCAN:
        raise AssertionError(f"محاولة إرسال إلى {url} أثناء الاختبار")
    if "symbols" in json:
        return _Resp({"data": [{"d": [7257.08, 7542.04, -1.6, -5.3]}]})
    names = [f["right"] for f in json.get("filter", []) if f.get("left") == "name"]
    if names:
        return _Resp({"data": [ROWS[n] for n in names[0] if n in ROWS]})
    return _Resp({"data": list(ROWS.values())})


def _fake_get(*a, **k):
    raise AssertionError("محاولة اتصال GET أثناء الاختبار")


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    sd = tmp_path / "scripts"; sd.mkdir()
    for f in ("intraday_us.py", "alert_guard.py", "alert_format.py"):
        shutil.copy(os.path.join(ROOT, "scripts", f), sd / f)
    (tmp_path / "us").mkdir()
    fake_vcp = types.ModuleType("vcp")
    fake_vcp.shapes_for = lambda pool, path: {"XYZ": {"shape": "VCP", "pivot": 50.0, "stop": 47.0, "note": "اختبار"}}
    monkeypatch.setitem(sys.modules, "vcp", fake_vcp)
    for m in ("alert_guard", "alert_format"):
        monkeypatch.delitem(sys.modules, m, raising=False)
    monkeypatch.setattr(requests, "post", _fake_post)
    monkeypatch.setattr(requests, "get", _fake_get)
    for k in ("TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID", "GITHUB_TOKEN", "GITHUB_REPOSITORY", "TEST_MSG"):
        monkeypatch.delenv(k, raising=False)
    return tmp_path


def _write_card(sb, date=..., raw=None):
    p = sb / "us" / "card.json"
    if raw is not None:
        p.write_text(raw, encoding="utf-8"); return
    card = {"source": "test", "rows": CARD_ROWS}
    if date is not ...:
        card["date"] = date
    p.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")


def _run(sb):
    out = io.StringIO()
    with freezegun.freeze_time("2026-12-08 20:00:00"), contextlib.redirect_stdout(out):   # 15:00 نيويورك، الثلاثاء
        try:
            runpy.run_path(str(sb / "scripts" / "intraday_us.py"), run_name="__main__")
        except SystemExit:
            pass
    st = json.loads((sb / "data" / "intraday_us" / "2026-12-08.json").read_text(encoding="utf-8"))
    return st, out.getvalue()


def test_case1_fresh_card_allows_entry(sandbox):
    _write_card(sandbox, "2026-12-08")
    st, _ = _run(sandbox)
    assert st["guard"]["card"]["fresh"] is True
    assert "CVLT|trigger" in st["sent"]
    assert not st["guard"].get("suppressed_entries")


def test_case2_and_3_stale_card_blocks_entry_keeps_stop_and_detector(sandbox):
    _write_card(sandbox, "2026-12-03")
    st, _ = _run(sandbox)
    assert st["guard"]["card"]["fresh"] is False
    assert "CVLT|trigger" not in st["sent"]                                   # الحالة 2
    assert "CVLT" in st["guard"]["suppressed_entries"]
    assert "2026-12-03" in st["guard"]["suppressed_entries"]["CVLT"]["reason"]
    assert "PNR|stop" in st["sent"]                                           # الحالة 3
    assert "XYZ|vcp" in st["sent"]                                            # الكاشف اليومي لا يُحجب


def test_case4_missing_card_blocks_entry_scan_continues(sandbox):
    st, _ = _run(sandbox)                                                     # لا يوجد us/card.json
    assert st["guard"]["card"]["fresh"] is False and "load_error" in st["guard"]["card"]
    assert not any(k.endswith("|trigger") for k in st["sent"])
    assert "XYZ|vcp" in st["sent"]


@pytest.mark.parametrize("variant", ["no_date_key", "bad_date", "corrupt_json"])
def test_case5_unreadable_date_blocks_entry(sandbox, variant):
    if variant == "no_date_key":
        _write_card(sandbox)
    elif variant == "bad_date":
        _write_card(sandbox, "غير-معروف")
    else:
        _write_card(sandbox, raw="{not json")
    st, _ = _run(sandbox)
    assert st["guard"]["card"]["fresh"] is False
    assert "CVLT|trigger" not in st["sent"]
    assert "XYZ|vcp" in st["sent"]


def test_case6_no_duplicate_alerts(sandbox):
    _write_card(sandbox, "2026-12-08")
    st1, _ = _run(sandbox)
    st2, out2 = _run(sandbox)
    assert st1["sent"] == st2["sent"]
    assert len(st2["runs"]) == 2
    assert "تنبيهات جديدة: 0" in out2


def test_case6b_suppressed_entry_not_released_later_same_day(sandbox):
    """بطاقة قديمة صباحاً ثم تبقى قديمة: الحجب يتكرر ولا يُرسل الدخول في الدورة التالية."""
    _write_card(sandbox, "2026-12-03")
    _run(sandbox)
    st, _ = _run(sandbox)
    assert "CVLT|trigger" not in st["sent"] and len(st["runs"]) == 2
