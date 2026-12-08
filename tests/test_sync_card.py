import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import sync_card as sc

CARD = [{"sym": "TASI", "group": "السوق"},
        {"sym": "6015", "name": "أمريكانا", "group": "مرشح", "trigger": 2.67, "stop": 2.46, "status": "تحت المراقبة", "close": 2.72},
        {"sym": "4144", "name": "رؤوم", "group": "احتياط"}]


def card(trigger=2.67):
    c = json.loads(json.dumps(CARD)); c[1]["trigger"] = trigger; return c


def hist(root, m="sa"):
    return [json.loads(l) for l in open(os.path.join(root, m, "card_history.jsonl"), encoding="utf-8")]


def cur(root, m="sa"):
    return json.load(open(os.path.join(root, m, "card.json"), encoding="utf-8"))


def test_first_write_copies_only_level_fields():
    with tempfile.TemporaryDirectory() as r:
        e = sc.sync("sa", card(), "2026-12-08", "claude/out/daily_card_2026-12-08.json", "laptop", root=r)
        assert e["action"] == "written"
        rows = cur(r)["rows"]
        assert rows == [{"sym": "6015", "name": "أمريكانا", "group": "مرشح", "trigger": 2.67, "stop": 2.46, "status": "تحت المراقبة"}]
        assert cur(r)["source_kind"] == "laptop"


def test_older_date_never_overwrites():
    with tempfile.TemporaryDirectory() as r:
        sc.sync("sa", card(), "2026-12-08", "claude/out/x", "laptop", root=r)
        e = sc.sync("sa", card(9.99), "2026-12-07", "claude/out/y", "laptop", root=r)
        assert e["action"] == "skipped" and cur(r)["date"] == "2026-12-08"
        assert cur(r)["rows"][0]["trigger"] == 2.67


def test_cloud_never_overwrites_laptop_same_date():
    with tempfile.TemporaryDirectory() as r:
        sc.sync("sa", card(), "2026-12-08", "claude/out/x", "laptop", root=r)
        e = sc.sync("sa", card(3.0), "2026-12-08", "cards/2026-12-08.json", "cloud", root=r)
        assert e["action"] == "skipped" and cur(r)["source_kind"] == "laptop"


def test_laptop_replaces_cloud_same_date_and_logs_changes():
    with tempfile.TemporaryDirectory() as r:
        sc.sync("sa", card(3.0), "2026-12-08", "cards/2026-12-08.json", "cloud", root=r)
        e = sc.sync("sa", card(2.67), "2026-12-08", "claude/out/x", "laptop", root=r)
        assert e["action"] == "written" and cur(r)["source_kind"] == "laptop"
        assert {"sym": "6015", "change": "field", "field": "trigger", "old": 3.0, "new": 2.67} in e["changes"]


def test_cloud_writes_newer_date_over_laptop():
    with tempfile.TemporaryDirectory() as r:
        sc.sync("sa", card(), "2026-12-07", "claude/out/x", "laptop", root=r)
        e = sc.sync("sa", card(), "2026-12-08", "cards/2026-12-08.json", "cloud", root=r)
        assert e["action"] == "written" and cur(r)["source_kind"] == "cloud"


def test_same_source_same_date_identical_is_skipped_changed_is_written():
    with tempfile.TemporaryDirectory() as r:
        sc.sync("sa", card(), "2026-12-08", "claude/out/x", "laptop", root=r)
        assert sc.sync("sa", card(), "2026-12-08", "claude/out/x", "laptop", root=r)["action"] == "skipped"
        assert sc.sync("sa", card(2.7), "2026-12-08", "claude/out/x", "laptop", root=r)["action"] == "written"


def test_history_is_append_only_and_records_skips():
    with tempfile.TemporaryDirectory() as r:
        sc.sync("sa", card(), "2026-12-08", "claude/out/x", "laptop", root=r)
        sc.sync("sa", card(), "2026-12-07", "claude/out/y", "laptop", root=r)
        sc.sync("sa", card(3.0), "2026-12-08", "cards/z", "cloud", root=r)
        h = hist(r)
        assert [x["action"] for x in h] == ["written", "skipped", "skipped"]


def test_old_file_without_source_kind_is_treated_by_its_source():
    with tempfile.TemporaryDirectory() as r:
        os.makedirs(os.path.join(r, "sa"))
        json.dump({"date": "2026-12-08", "source": "claude/out/daily_card_2026-12-08.json (بطاقة اللابتوب)", "rows": []},
                  open(os.path.join(r, "sa", "card.json"), "w", encoding="utf-8"))
        e = sc.sync("sa", card(), "2026-12-08", "cards/2026-12-08.json", "cloud", root=r)
        assert e["action"] == "skipped"


def test_infer_kind_and_cli_compat():
    assert sc.infer_kind("cards/2026-12-08.json") == "cloud"
    assert sc.infer_kind("claude/out/daily_card_2026-12-08.json") == "laptop"


def test_empty_card_raises():
    with tempfile.TemporaryDirectory() as r:
        try:
            sc.sync("sa", [{"sym": "TASI", "group": "السوق"}], "2026-12-08", "x", "laptop", root=r)
            assert False
        except ValueError:
            pass
