"""FINVIZ Industry Mapping Engine — بطلب المستخدم 2026-12-03 (الحل الأول).
يقابل أفضل صناعة في FINVIZ (من صفحة المجموعات المسموحة groups.ashx فقط) بصناعات TradingView في المستودع.
- لا يستخدم Screener ولا صفحات الأسهم في FINVIZ، ولا يتجاوز robots.txt.
- لا يغيّر بيانات TradingView الأصلية ولا المرشح ولا قواعد الدخول والخروج.
- لا يستخدم إلا الصفوف التي حالتها Approved في mapping/finviz_tv_map.csv (موافقة المستخدم)؛
  Exact وHigh لا تُستخدم قبل الموافقة، وApproximate وUnmatched لا تُستخدم أبداً دون قرار صريح لكل صف.
الاستخدام:  python scripts/finviz_map.py "Computer Hardware"
"""
import csv, os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, "mapping", "finviz_tv_map.csv")

def load():
    with open(MAP, newline="") as f:
        return list(csv.DictReader(f))

def tv_industries_for(finviz_industry, rows=None):
    """صناعات TradingView المعتمدة المقابلة لصناعة FINVIZ، والصفوف المعلقة للعلم فقط."""
    rows = rows or load()
    approved, pending = [], []
    for r in rows:
        cands = [x.strip() for x in r["finviz_industry"].split("|") if x.strip()]
        if finviz_industry not in cands: continue
        if r["mapping_status"] == "Approved" and (len(cands) == 1 or r.get("approved_finviz") == finviz_industry):
            approved.append(r["tv_industry"])
        else:
            pending.append({"tv_industry": r["tv_industry"], "confidence": r["confidence"], "status": r["mapping_status"]})
    return {"finviz_industry": finviz_industry, "tv_industries": approved, "not_used_pending": pending}

if __name__ == "__main__":
    print(json.dumps(tv_industries_for(sys.argv[1] if len(sys.argv) > 1 else "Computer Hardware"), ensure_ascii=False, indent=1))
