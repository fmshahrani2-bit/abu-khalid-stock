"""فحص السوق الأمريكي كاملاً أثناء الجلسة (كل 15 دقيقة) وإرسال تنبيهات تلقرام وGitHub.
قواعد الكورس للسوق الأمريكي (Demo_Rules_US وبطاقة الأمريكي): المؤشر S&P 500 فوق متوسط 50 حتى يخدم السوق،
فلترة: عائد سنة > 20%، فوق متوسط 30 أسبوعاً و200 يوم، نمو مبيعات ≥ 25%، سعر ≥ 10، سيولة > 200 ألف؛
الاختراق بحجم ≥ 1.5×، لا مطاردة فوق 3% من نقطة الدخول، لا دخول قبل النتائج (10 أيام تداول ≈ 14 يوماً).
إشارات أولية آلية للفت النظر فقط، ليست توصية ولا حكم العين. كل تنبيه مرة واحدة لكل سهم ونوع في اليوم."""
import json, os, re, datetime as dt, requests
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ny = dt.datetime.now(ZoneInfo("America/New_York")); ry = dt.datetime.now(ZoneInfo("Asia/Riyadh"))
TEST = bool(os.environ.get("TEST_MSG"))
open_ = ny.replace(hour=9, minute=30, second=0); close_ = ny.replace(hour=16, minute=10, second=0)
if not TEST and (ny.weekday() > 4 or not (open_ <= ny <= close_)):
    print(f"خارج جلسة السوق الأمريكي ({ny:%a %H:%M} نيويورك)؛ لا فحص"); raise SystemExit(0)
day = ny.strftime("%Y-%m-%d")
SD = os.path.join(ROOT, "data", "intraday_us"); os.makedirs(SD, exist_ok=True)
SF = os.path.join(SD, f"{day}.json")
state = json.load(open(SF, encoding="utf-8")) if os.path.exists(SF) else {"sent": {}, "runs": []}
if TEST: state = {"sent": {}, "runs": [], "issue": state.get("issue")}; SF = os.path.join(SD, f"{day}_test.json")   # تجربة: رسالة اختبار واحدة، ويُحفظ سجل تسليمها في ملف منفصل

SCAN = "https://scanner.tradingview.com/america/scan"
def post(body):
    r = requests.post(SCAN, json=body, timeout=40); r.raise_for_status(); return r.json()
cols = ["name", "description", "exchange", "close", "change", "Perf.1M", "Perf.3M", "Perf.Y", "SMA20", "SMA50", "SMA200",
        "SMA30|1W", "price_52_week_high", "total_revenue_yoy_growth_fq", "earnings_release_next_date", "relative_volume_intraday|5"]
flt = [{"left": "type", "operation": "equal", "right": "stock"},
       {"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]},
       {"left": "Perf.Y", "operation": "greater", "right": 20},
       {"left": "average_volume_30d_calc", "operation": "greater", "right": 200000},
       {"left": "close", "operation": "egreater", "right": 10}]
rows = [dict(zip(cols, x["d"])) for x in post({"filter": flt, "options": {"lang": "en"}, "markets": ["america"], "columns": cols, "range": [0, 3000]})["data"]]
spx = dict(zip(["close", "SMA50", "Perf.1M", "Perf.3M"], post({"symbols": {"tickers": ["SP:SPX"]}, "columns": ["close", "SMA50", "Perf.1M", "Perf.3M"]})["data"][0]["d"]))

try:   # فرع تجريبي 2026-12-09: غياب البطاقة أو تلفها لا يوقف الفحص؛ تاريخها غير معروف فيُحجب الدخول، ويستمر الكاشف اليومي
    CJ = json.load(open(os.path.join(ROOT, "us", "card.json"), encoding="utf-8"))
    if not isinstance(CJ, dict): raise ValueError("card.json ليس كائناً")
except Exception as _e:
    CJ = {"date": None, "rows": [], "load_error": f"{type(_e).__name__}: {_e}"[:160]}
card = {r["sym"]: r for r in CJ.get("rows", []) if isinstance(r, dict) and r.get("sym")}
# حارس التنبيهات (2026-12-08): حداثة البطاقة، وصحة كل مستوى، وسجل التسليم
import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alert_guard as G
FR = G.card_freshness(CJ.get("date"), "us", ny.date())
_wl, _wd = G.last_written(os.path.join(ROOT, "us", "card_history.jsonl"))
WRITTEN = _wl if _wd == CJ.get("date") else G.written_levels_from(CJ)
state.setdefault("guard", {})["card"] = {k: FR.get(k) for k in ("card_date", "fresh", "last_session")}
if CJ.get("load_error"): state["guard"]["card"]["load_error"] = CJ["load_error"]
print("بطاقة المستويات:", FR)
# أسعار أسهم البطاقة التي قد لا تمر بفلتر الماسح (مثل أسهم ذكرها المحاضر وعائد سنتها أقل)
miss = [s for s in card if s not in {r["name"] for r in rows}]
if miss:
    extra = post({"filter": [{"left": "name", "operation": "in_range", "right": miss}, {"left": "type", "operation": "in_range", "right": ["stock", "fund", "dr"]}],
                  "options": {"lang": "en"}, "markets": ["america"], "columns": cols, "range": [0, 500]})["data"]
    rows += [dict(zip(cols, x["d"])) for x in extra]

gt = lambda a, b: a is not None and b is not None and a > b
base = lambda r: gt(r["close"], r["SMA30|1W"]) and gt(r["close"], r["SMA200"]) and (r["total_revenue_yoy_growth_fq"] or 0) >= 25 and gt(r["Perf.Y"], 20)
cand = lambda r: base(r) and gt(r["close"], r["SMA20"]) and gt(r["Perf.1M"], spx["Perf.1M"]) and gt(r["Perf.3M"], spx["Perf.3M"])
serve = gt(spx["close"], spx["SMA50"])
try: LECT = {m["sym"] for m in json.load(open(os.path.join(ROOT, "lecturer", "latest.json"), encoding="utf-8")).get("us_mentions", [])}
except Exception: LECT = set()
from vcp import shapes_for
_ex = {r["name"]: r.get("exchange") or "NASDAQ" for r in rows}
pool = [(r["name"], _ex[r["name"]]) for r in rows if cand(r)] + [(k, _ex.get(k, "NASDAQ")) for k, v in card.items() if v.get("group") in ("ذكره المحاضر", "مرشح")] + [(k, _ex.get(k, "NASDAQ")) for k in LECT]
shapes = shapes_for(list(dict.fromkeys(pool)), os.path.join(ROOT, "data", "shapes", f"us_{day}.json"))
_mkt = "السوق يخدم (S&P 500 فوق متوسط 50)" if serve else "السوق لا يخدم (S&P 500 تحت متوسط 50): لا دخول جديد في الديمو"

import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alert_format import line, build
msgs = []          # (القسم، السطر)
def alert(sym, kind, sec, text):
    k = f"{sym}|{kind}"
    if k in state["sent"]: return
    state["sent"][k] = ry.strftime("%H:%M"); msgs.append((sec, text))
def earn(r):
    er = r.get("earnings_release_next_date")
    if not er: return ""
    d = dt.datetime.fromtimestamp(er, ZoneInfo("America/New_York"))
    return f"⚠️ النتائج {d:%m-%d}، لا دخول قبلها" if 0 <= (d.date() - ny.date()).days <= 14 else ""

if serve: alert("SPX", "above50", "market", line("S&P 500", round(spx["close"]), extra=f"تجاوز متوسط 50 ({spx['SMA50']:.0f})، يُحكم بالإغلاق"))

hits = []
for r in rows:
    s = r["name"]; c = r["close"]
    if c is None: continue
    rv = r.get("relative_volume_intraday|5")
    pc = c / (1 + (r["change"] or 0) / 100)          # إغلاق أمس
    cr = card.get(s)
    ok_lv, why = G.validate(s, cr, c, WRITTEN) if (cr and cr.get("trigger")) else (True, "")
    if cr and cr.get("trigger") and not ok_lv:
        alert(s, "badlevel", "bad", line(s, round(c, 2), extra=why)); cr = None
    if cr and cr.get("group") in ("ذكره المحاضر", "مرشح") and cr.get("trigger"):
        nm = f"{s} ⭐" if cr["group"] == "ذكره المحاضر" or s in LECT else s
        t, st = cr["trigger"], cr.get("stop")
        old = "" if FR["fresh"] else f"مستوى قديم من {FR['card_date']}"
        shape = cr.get("shape") or shapes.get(s, {}).get("shape")   # من مهمة الأمريكي اليومية، وإلا الكشف السحابي
        has_shape = shape in ("VCP", "شيك أوت")
        if c > t >= pc and has_shape:                  # عبر الدخول اليوم فقط، وفي سهم له شكل من الكورس
            tag = shape
            ok_entry, why_blocked = G.entry_allowed(FR)   # فرع تجريبي: لا تنبيه دخول من بطاقة قديمة
            if ok_entry:
                alert(s, "trigger", "chase" if c > t * 1.03 else "ready", line(nm, round(c, 2), t, st, rv, " — ".join(x for x in (tag, earn(r), old) if x)))
            else:
                sup = state.setdefault("guard", {}).setdefault("suppressed_entries", {})
                sup.setdefault(s, {"at": ry.strftime("%H:%M"), "price": round(c, 2), "trigger": t, "stop": st, "reason": why_blocked})
        if st and c < st <= pc and cr.get("status") != "أُبطلت الفرضية":
            alert(s, "stop", "stop", line(nm, round(c, 2), stop=st, extra=old))
    sh = shapes.get(s)
    if sh and sh.get("pivot") and not (cr and cr.get("trigger") and cr.get("shape")):
        pv, st = sh["pivot"], sh["stop"]
        if c > pv >= pc:
            hits.append((rv or 0, s, "chase" if c > pv * 1.03 else "vcp",
                         line(f"{s} ⭐" if (cr and cr.get("group") == "ذكره المحاضر") or s in LECT else s, round(c, 2), round(pv, 2), round(st, 2), rv,
                              " — ".join(x for x in (f"{sh['shape']}: {sh['note']}", earn(r)) if x))))
for rv, s, sec, t in sorted(hits, reverse=True)[:12]: alert(s, "vcp", sec, t)
if TEST:   # رسالة اختبار واحدة فقط (لا تكرار لتنبيهات اليوم)، فيها حالة حارس المستويات
    nbad = sum(1 for k, _ in msgs if k == "bad")
    msgs = [("plan", f"✅ رسالة تجربة: فحص السوق الأمريكي يعمل. بطاقة المستويات {FR['card_date']} " + ("حديثة" if FR["fresh"] else "ليست محدثة") + f"، والمستويات المرفوضة {nbad}.")]

state["runs"].append(ry.strftime("%H:%M"))
json.dump(state, open(SF, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{ry:%H:%M} الرياض ({ny:%H:%M} نيويورك) | {len(rows)} سهماً | SPX {spx['close']} | تنبيهات جديدة: {len(msgs)}")
if not msgs: raise SystemExit(0)
_lvl_used = any(k in ("ready", "chase", "stop") for k, _ in msgs)
text = build(f"🇺🇸 تنبيهات السوق الأمريكي — {ry:%H:%M} الرياض", msgs, serve, "S&P 500",
             warn=FR["label"] if _lvl_used else "") + "\n\u200f⭐ = سهم ذكره أبو خالد للمتابعة."
print(text)
_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

gh_tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
if gh_tok and repo:
    H = {"Authorization": f"Bearer {gh_tok}", "Accept": "application/vnd.github+json"}; api = f"https://api.github.com/repos/{repo}"
    title = f"تنبيهات السوق الأمريكي {day}"; num = state.get("issue")
    if not num:
        ex = [i for i in requests.get(f"{api}/issues", headers=H, params={"state": "all", "labels": "alerts-us", "per_page": 20}, timeout=30).json()
              if isinstance(i, dict) and i.get("title") == title]
        num = ex[0]["number"] if ex else requests.post(f"{api}/issues", headers=H, json={"title": title, "labels": ["alerts-us"], "assignees": [repo.split("/")[0]],
              "body": "تنبيهات آلية من فحص السوق الأمريكي أثناء الجلسة. إشارات أولية، ليست توصية ولا حكم العين."}, timeout=30).json()["number"]
        state["issue"] = num; json.dump(state, open(SF, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:
        gr = requests.post(f"{api}/issues/{num}/comments", headers=H, json={"body": text}, timeout=30)
        G.record_delivery(state, "github", gr.status_code == 201, f"HTTP {gr.status_code} comment {gr.json().get('id') if gr.ok else gr.text[:120]}", _at)
        print("github comment:", gr.status_code)
    except Exception as e:
        G.record_delivery(state, "github", False, f"error {e}", _at)
else:
    G.record_delivery(state, "github", False, "غير مهيأ (لا GITHUB_TOKEN)", _at)

tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
if tok and chat:
    tok = re.sub(r"\s+", "", tok); tok = tok[3:] if tok.lower().startswith("bot") else tok
    for i in range(0, len(text), 3800):
        try:
            tr = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat.strip(), "text": text[i:i+3800]}, timeout=30)
            j = tr.json()
            G.record_delivery(state, "telegram", tr.status_code == 200 and j.get("ok"),
                              f"HTTP {tr.status_code} message_id {j.get('result', {}).get('message_id')}" if j.get("ok") else f"HTTP {tr.status_code} {j.get('description')}", _at)
            print("telegram:", tr.status_code, j.get("description", "ok"))
        except Exception as e:
            G.record_delivery(state, "telegram", False, f"error {e}", _at)
else:
    G.record_delivery(state, "telegram", False, "غير مهيأ (TELEGRAM_TOKEN أو TELEGRAM_CHAT_ID غير موجود في أسرار المستودع)", _at)
json.dump(state, open(SF, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
