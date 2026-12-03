"""مؤشرات قطاعات تداول الرسمية — أداء الأسبوع (طريقة أبو خالد: "نذهب إلى أفضل قطاع خلال الأسبوع"، S24 03:38؛ S16 41:38–43:50).
بطلب المستخدم 2026-12-03 (البند 3: تطبيق منهج القطاع على السعودي). قراءة فقط من ماسح TradingView (المؤشرات القطاعية لتداول نفسها).
المخرج: data/sa_sectors.json مرتباً بأداء الأسبوع، والأول هو الأفضل."""
import json, os, datetime as dt, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLS = ["name", "description", "close", "change", "Perf.W", "Perf.1M", "type", "subtype"]
r = requests.post("https://scanner.tradingview.com/ksa/scan", json={"filter": [{"left": "type", "operation": "equal", "right": "index"}],
                  "columns": COLS, "range": [0, 200]}, timeout=60).json()
rows = [dict(zip(COLS, x["d"]), sym=x["s"]) for x in r.get("data", [])]
rows.sort(key=lambda x: -(x.get("Perf.W") if x.get("Perf.W") is not None else -1e9))
json.dump({"computed": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "indices": rows},
          open(os.path.join(ROOT, "data", "sa_sectors.json"), "w"), ensure_ascii=False, indent=1)
for x in rows: print(x["sym"], x["description"], x.get("Perf.W"))
