"""يحوّل بطاقة اليوم إلى ملف مستويات التنبيه في المستودع (sa/card.json أو us/card.json)، مع سجل تاريخي.

السبب (2026-12-04): مهمتا الجهاز لا تملكان صلاحية الرفع إلى المستودع، فتنسخ المهام
السحابية البطاقة من المشروع (claude/out/us_card_<date>.json أو daily_card_<date>.json)
إلى us/card.json أو sa/card.json. لا يحسب شيئاً ولا يغيّر أي مستوى؛ ينسخ الحقول فقط.

تعديل 2026-12-08 (قرار المستخدم: "اعتماد المزامنة السحابية لمستويات التنبيه، مع حفظ سجل تاريخي
ومنع استبدال البيانات الأحدث ببيانات أقدم"):
- لكل ملف مصدر: "laptop" (بطاقة اللابتوب من المشروع) أو "cloud" (البطاقة السحابية cards/<date>.json).
- لا يُكتب تاريخ أقدم فوق أحدث أبداً.
- في التاريخ نفسه: بطاقة اللابتوب تكتب فوق السحابية، والسحابية لا تكتب فوق بطاقة اللابتوب.
- في التاريخ نفسه والمصدر نفسه: يُكتب فقط إذا تغيّرت الصفوف (تشغيل لاحق مصحَّح).
- كل محاولة (كتابة أو تخطٍّ) تُلحق سطراً في <market>/card_history.jsonl مع الفروق صفاً صفاً.
  السجل إلحاقي فقط: لا يُحذف منه ولا يُعدَّل.

الاستعمال:
  python scripts/sync_card.py us|sa <ملف البطاقة> <تاريخ البطاقة> <اسم المصدر> [--source laptop|cloud]
إن لم يُعطَ --source يُستنتج من اسم المصدر: ما يبدأ بـ cards/ = cloud، وغيره = laptop.
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = {"ذكره المحاضر", "مرشح", "مستبعد"}
FIELDS = {
    "us": ["sym", "group", "trigger", "stop", "status", "shape",
           "fv_sector", "fv_sector_rank", "fv_industry", "fv_industry_rank"],
    "sa": ["sym", "name", "group", "trigger", "stop", "status"],
}
KINDS = ("laptop", "cloud")


def infer_kind(source):
    return "cloud" if str(source).replace("\\", "/").startswith("cards/") else "laptop"


def convert(market, card, date, source, kind):
    rows = card.get("rows", card) if isinstance(card, dict) else card
    out = []
    for r in rows:
        if not isinstance(r, dict) or r.get("group") not in GROUPS:
            continue
        out.append({k: r.get(k) for k in FIELDS[market] if k in r})
    return {"date": date, "source": source, "source_kind": kind, "rows": out}


def diff_rows(old_rows, new_rows):
    """فروق صفاً صفاً: أُضيف، خرج، وتغيّر حقل."""
    o = {str(r.get("sym")): r for r in old_rows or []}
    n = {str(r.get("sym")): r for r in new_rows or []}
    ch = []
    for s in n.keys() - o.keys():
        ch.append({"sym": s, "change": "added", "new": n[s]})
    for s in o.keys() - n.keys():
        ch.append({"sym": s, "change": "removed", "old": o[s]})
    for s in sorted(n.keys() & o.keys()):
        for k in sorted(set(n[s]) | set(o[s])):
            if n[s].get(k) != o[s].get(k):
                ch.append({"sym": s, "change": "field", "field": k, "old": o[s].get(k), "new": n[s].get(k)})
    return ch


def decide(old, new):
    """يعيد (اكتب؟، السبب)."""
    if not old:
        return True, "no previous file"
    od, nd = old.get("date", ""), new["date"]
    ok = old.get("source_kind") or infer_kind(old.get("source", ""))
    nk = new["source_kind"]
    if od > nd:
        return False, f"older date: repo has {od}, incoming {nd}"
    if od < nd:
        return True, f"newer date {nd} over {od}"
    # التاريخ نفسه
    if ok == "laptop" and nk == "cloud":
        return False, "same date: laptop card already synced; cloud never overwrites laptop"
    if ok == "cloud" and nk == "laptop":
        return True, "same date: laptop card replaces cloud card"
    if old.get("rows") == new["rows"]:
        return False, "same date, same source, identical rows"
    return True, "same date, same source, rows changed (later corrected run)"


def sync(market, card, date, source, kind, root=ROOT, now=None):
    if market not in FIELDS:
        raise ValueError("market must be us or sa")
    if kind not in KINDS:
        raise ValueError("source must be laptop or cloud")
    new = convert(market, card, date, source, kind)
    if not new["rows"]:
        raise ValueError("no rows in card; nothing written")
    dst = os.path.join(root, market, "card.json")
    try:
        old = json.load(open(dst, encoding="utf-8"))
    except Exception:
        old = None
    write, reason = decide(old, new)
    entry = {
        "at": (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "market": market, "date": date, "source_kind": kind, "source": source,
        "action": "written" if write else "skipped", "reason": reason,
        "prev": {"date": (old or {}).get("date"), "source_kind": (old or {}).get("source_kind") or (infer_kind((old or {}).get("source", "")) if old else None)},
        "changes": diff_rows((old or {}).get("rows"), new["rows"]) if write else [],
    }
    if write:   # لقطة المستويات المكتوبة: يتحقق منها حارس التنبيهات (سلسلة الحفظ)
        entry["levels"] = {str(r.get("sym")): [r.get("trigger"), r.get("stop")] for r in new["rows"] if r.get("trigger")}
    os.makedirs(os.path.join(root, market), exist_ok=True)
    if write:
        tmp = dst + ".tmp"
        json.dump(new, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, dst)
    with open(os.path.join(root, market, "card_history.jsonl"), "a", encoding="utf-8") as h:
        h.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def main():
    args = sys.argv[1:]
    kind = None
    if "--source" in args:
        i = args.index("--source")
        kind = args[i + 1]
        args = args[:i] + args[i + 2:]
    if len(args) != 4:
        sys.exit(__doc__)
    market, path, date, source = args
    kind = kind or infer_kind(source)
    try:
        e = sync(market, json.load(open(path, encoding="utf-8")), date, source, kind)
    except ValueError as ex:
        sys.exit(str(ex))
    if e["action"] == "written":
        print(f"wrote {market}/card.json: date {date} ({kind}); {len(e['changes'])} changes; {e['reason']}")
    else:
        print(f"skip: {e['reason']}")


if __name__ == "__main__":
    main()
