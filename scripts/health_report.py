"""تقرير صحة يومي يُرسل إلى تلقرام (المرحلة الأولى للتحويل السحابي، طلب المستخدم 2026-12-08:
"المطلوب إثبات أن دورة العمل كاملة تعمل من جمع البيانات إلى وصول النتيجة إلى هاتفك").
يقرأ الأدلة من ملفات المستودع فقط (لا يحكم على الأسهم ولا يغيّر شيئاً): سجل الصحة ops/health/<date>.jsonl،
وحالة حلقتي الجلسة data/intraday/<date>.json وdata/intraday_us/<date>.json (عدد الفحوص وإيصالات التسليم)،
وفحص حداثة البيانات، وتاريخ ومصدر مستويات التنبيه وحداثتها، ووجود البطاقتين.
يرسل الملخص إلى تلقرام ويسجّل إيصال الإرسال (رقم الرسالة أو السبب) في ops/health/<date>.jsonl.
الاستعمال: python scripts/health_report.py [YYYY-MM-DD]"""
import datetime as dt, json, os, re, subprocess, sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alert_guard as G

ry = dt.datetime.utcnow() + dt.timedelta(hours=3)
D = sys.argv[1] if len(sys.argv) > 1 else ry.strftime("%Y-%m-%d")
day = dt.date.fromisoformat(D)
J = lambda *p: os.path.join(ROOT, *p)


def load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


lines = [f"🩺 تقرير صحة النظام السحابي — {D}"]
health = []
if os.path.exists(J("ops", "health", f"{D}.jsonl")):
    for ln in open(J("ops", "health", f"{D}.jsonl"), encoding="utf-8"):
        try: health.append(json.loads(ln))
        except Exception: pass
ok_all = True

# 1) المهام السحابية
tasks = {}
for h in health:
    k = h.get("task", "?") + ("/" + h["branch"] if h.get("branch") else "") + ("/" + h["pass"] if h.get("pass") else "")
    tasks.setdefault(k, []).append(h)
if tasks:
    for k, hs in tasks.items():
        bad = [h for h in hs if not h.get("ok")]
        ok_all &= not bad
        lines.append(("✅ " if not bad else "❌ ") + f"{k}: " + (hs[-1].get("detail", "")[:90] if not bad else bad[-1].get("detail", "")[:90]))
else:
    lines.append("❌ لا سجلات للمهام السحابية اليوم"); ok_all = False

# 2) حداثة بيانات الإغلاق السعودي
if day.weekday() in (6, 0, 1, 2, 3):
    r = subprocess.run([sys.executable, J("scripts", "check_fresh.py"), D], capture_output=True, text=True)
    fresh = r.returncode == 0
    ok_all &= fresh
    lines.append(("✅" if fresh else "❌") + " بيانات إغلاق تاسي " + ("حديثة" if fresh else "غير حديثة"))

# 3) حلقتا الجلسة: الفحوص وإيصالات التسليم
for name, sub in (("الجلسة السعودية", "intraday"), ("الجلسة الأمريكية", "intraday_us")):
    st = load(J("data", sub, f"{D}.json"))
    if not st:
        lines.append(f"• {name}: لا فحص مسجل لهذا التاريخ"); continue
    dl = st.get("delivery", [])
    tg = [d for d in dl if d["channel"] == "telegram"]
    tg_ok = sum(1 for d in tg if d["ok"])
    runs = st.get("runs", [])
    lines.append(f"• {name}: {len(runs)} فحصاً ({runs[0] if runs else '-'}–{runs[-1] if runs else '-'})، تنبيهات {len(st.get('sent', {}))}، "
                 f"تسليم تلقرام {tg_ok}/{len(tg)}" + (f" ❌ {tg[-1]['detail']}" if tg and not tg[-1]['ok'] else ""))
    if tg and tg_ok < len(tg): ok_all = False

# 4) مستويات التنبيه
for m, f in (("sa", J("sa", "card.json")), ("us", J("us", "card.json"))):
    c = load(f, {})
    today = day + dt.timedelta(days=1) if m == "sa" else day   # الفحص لجلسة الغد السعودية؛ الأمريكية تُفحص الليلة نفسها
    fr = G.card_freshness(c.get("date"), m, today)
    src = c.get("source_kind") or ("cloud" if str(c.get("source", "")).startswith("cards") else "laptop")
    lines.append(("✅ " if fr["fresh"] else "⚠️ ") + f"مستويات {'السعودي' if m == 'sa' else 'الأمريكي'}: {c.get('date')} ({'سحابة' if src == 'cloud' else 'لابتوب'})" + ("" if fr["fresh"] else " — ليست محدثة"))
    ok_all &= fr["fresh"]

# 5) البطاقات
lines.append(("✅" if os.path.exists(J("cards", f"{D}.json")) else "•") + f" البطاقة السعودية السحابية {D}: " + ("موجودة" if os.path.exists(J("cards", f"{D}.json")) else "غير موجودة"))
lines.append(("✅" if os.path.exists(J("cards_us", f"{D}.json")) else "•") + f" البطاقة الأمريكية السحابية {D}: " + ("موجودة" if os.path.exists(J("cards_us", f"{D}.json")) else "غير موجودة"))
lines.insert(1, "الخلاصة: " + ("كل الحلقات تعمل" if ok_all else "يوجد خلل، التفاصيل أدناه"))
text = "\n".join("‏" + x for x in lines)
print(text)

at = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
rec = {"at": at, "task": "health-report", "ok": False, "detail": ""}
if tok and chat:
    tok = re.sub(r"\s+", "", tok); tok = tok[3:] if tok.lower().startswith("bot") else tok
    try:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat.strip(), "text": text}, timeout=30)
        j = r.json(); rec.update(ok=bool(j.get("ok")), detail=f"telegram HTTP {r.status_code} message_id {j.get('result', {}).get('message_id')}" if j.get("ok") else f"telegram HTTP {r.status_code} {j.get('description')}")
    except Exception as e:
        rec["detail"] = f"telegram error {e}"
else:
    rec["detail"] = "telegram غير مهيأ"
os.makedirs(J("ops", "health"), exist_ok=True)
with open(J("ops", "health", f"{D}.jsonl"), "a", encoding="utf-8") as h:
    h.write(json.dumps(rec, ensure_ascii=False) + "\n")
print(rec)
