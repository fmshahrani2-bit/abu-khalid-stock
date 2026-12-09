"""رسالة تلقرام اختيارية: تعمل فقط إذا وُجد TELEGRAM_TOKEN وTELEGRAM_CHAT_ID في أسرار المستودع.
إغلاق تاسي وأخطاء التحديث فقط؛ ليست حكم العين. (خطة مركز أمريكانا أُلغيت ببيعه 2026-12-09.)"""
import json, os, requests
tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
if not tok or not chat: print("no telegram secrets; skip"); raise SystemExit(0)
S = json.load(open("data/summary.json", encoding="utf-8"))
lines = [f"تحديث البيانات {S['run_utc']} UTC"]
for it in S["items"]:
    if it["sym"] == "TASI":
        lines.append(f"{it['name']}: {it['close']} ({it['date']})")
if S["errors"]: lines.append("أخطاء: " + "; ".join(S["errors"])[:300])
r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat, "text": "\n".join(lines)}, timeout=30)
print("telegram:", r.status_code, r.json().get("result", {}).get("message_id") if r.ok else r.text[:200])
