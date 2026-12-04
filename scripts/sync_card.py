"""يحوّل بطاقة المشروع اليومية إلى ملف مستويات التنبيه في المستودع.

السبب (2026-12-04): مهمتا الجهاز لا تملكان صلاحية الرفع إلى المستودع، فتنسخ المهام
السحابية البطاقة من المشروع (claude/out/us_card_<date>.json أو daily_card_<date>.json)
إلى us/card.json أو sa/card.json. لا يحسب شيئاً ولا يغيّر أي مستوى؛ ينسخ الحقول فقط.

الاستعمال: python scripts/sync_card.py us|sa <ملف البطاقة> <تاريخ البطاقة> <اسم مستند المشروع>
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = {"ذكره المحاضر", "مرشح", "مستبعد"}
FIELDS = {
    "us": ["sym", "group", "trigger", "stop", "status", "shape",
           "fv_sector", "fv_sector_rank", "fv_industry", "fv_industry_rank"],
    "sa": ["sym", "name", "group", "trigger", "stop", "status"],
}


def convert(market, card, date, source):
    rows = card.get("rows", card) if isinstance(card, dict) else card
    out = []
    for r in rows:
        if not isinstance(r, dict) or r.get("group") not in GROUPS:
            continue
        out.append({k: r.get(k) for k in FIELDS[market] if k in r})
    return {"date": date, "source": source, "rows": out}


def main():
    market, path, date, source = sys.argv[1:5]
    if market not in FIELDS:
        sys.exit("market must be us or sa")
    new = convert(market, json.load(open(path, encoding="utf-8")), date, source)
    if not new["rows"]:
        sys.exit("no rows in card; nothing written")
    dst = os.path.join(ROOT, market, "card.json")
    try:
        old_date = json.load(open(dst, encoding="utf-8")).get("date", "")
    except Exception:
        old_date = ""
    if old_date and old_date >= date:
        print(f"skip: {dst} already {old_date}")
        return
    json.dump(new, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {dst}: {len(new['rows'])} rows, date {date} (was {old_date or 'none'})")


if __name__ == "__main__":
    main()
