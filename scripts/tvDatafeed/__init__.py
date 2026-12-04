"""نسخة محلية مصغّرة من واجهة tvDatafeed (TvDatafeed().get_hist وInterval) — 2026-12-05.

السبب: مستودع المكتبة الأصلي (github.com/rongardF/tvdatafeed) صار يرفض الاستنساخ في GitHub Actions،
فتوقفت كل سير العمل التي تثبّته. هذه النسخة تقرأ الشموع فقط من خادم بيانات TradingView العام
(الوضع غير المسجّل نفسه الذي كانت المكتبة تستعمله)، بالواجهة نفسها التي تستدعيها سكربتات المستودع،
فلا يتغير أي سكربت. قراءة فقط، بلا حساب ولا كلمة مرور.
"""
import datetime
import enum
import json
import random
import re
import string

import pandas as pd
from websocket import create_connection

__all__ = ["TvDatafeed", "Interval"]


class Interval(enum.Enum):
    in_1_minute = "1"
    in_3_minute = "3"
    in_5_minute = "5"
    in_15_minute = "15"
    in_30_minute = "30"
    in_45_minute = "45"
    in_1_hour = "1H"
    in_2_hour = "2H"
    in_3_hour = "3H"
    in_4_hour = "4H"
    in_daily = "1D"
    in_weekly = "1W"
    in_monthly = "1M"


_WS_URL = "wss://data.tradingview.com/socket.io/websocket"
_HEADERS = ["Origin: https://data.tradingview.com"]
_FRAME = re.compile(r"~m~(\d+)~m~")


def _session(prefix):
    return prefix + "".join(random.choice(string.ascii_lowercase) for _ in range(12))


def _frame(func, params):
    body = json.dumps({"m": func, "p": params}, separators=(",", ":"))
    return "~m~%d~m~%s" % (len(body), body)


def _split(raw):
    """يفك رسائل ~m~len~m~ إلى نصوص."""
    out, pos = [], 0
    while True:
        m = _FRAME.search(raw, pos)
        if not m:
            break
        n = int(m.group(1))
        start = m.end()
        out.append(raw[start:start + n])
        pos = start + n
    return out


class TvDatafeed:
    def __init__(self, username=None, password=None, timeout=10):
        self.token = "unauthorized_user_token"
        self.timeout = timeout
        self.ws = None

    def _send(self, func, params):
        self.ws.send(_frame(func, params))

    def get_hist(self, symbol, exchange="NSE", interval=Interval.in_daily, n_bars=10, fut_contract=None,
                 extended_session=False):
        full = symbol if ":" in symbol else "%s:%s" % (exchange, symbol)
        if fut_contract:
            full = "%s%d!" % (full, fut_contract)
        iv = interval.value if isinstance(interval, Interval) else str(interval)
        chart, quote = _session("cs_"), _session("qs_")
        self.ws = create_connection(_WS_URL, header=_HEADERS, timeout=self.timeout)
        try:
            self._send("set_auth_token", [self.token])
            self._send("chart_create_session", [chart, ""])
            self._send("quote_create_session", [quote])
            self._send("quote_add_symbols", [quote, full])
            sess = "extended" if extended_session else "regular"
            self._send("resolve_symbol", [chart, "symbol_1",
                                          "=" + json.dumps({"symbol": full, "adjustment": "splits", "session": sess},
                                                           separators=(",", ":"))])
            self._send("create_series", [chart, "s1", "s1", "symbol_1", iv, int(n_bars)])
            self._send("switch_timezone", [chart, "exchange"])
            bars, error = [], False
            while True:
                try:
                    raw = self.ws.recv()
                except Exception:
                    break
                done = False
                for msg in _split(raw):
                    if msg.startswith("~h~"):          # نبضة الخادم: تُعاد كما هي
                        self.ws.send("~m~%d~m~%s" % (len(msg), msg))
                        continue
                    try:
                        j = json.loads(msg)
                    except ValueError:
                        continue
                    m = j.get("m")
                    if m in ("symbol_error", "series_error", "critical_error", "protocol_error"):
                        error = True
                        done = True
                    elif m in ("timescale_update", "du"):
                        try:
                            s = j["p"][1]["s1"]["s"]
                        except (KeyError, IndexError, TypeError):
                            s = []
                        for b in s:
                            v = b.get("v", [])
                            if len(v) >= 5:
                                bars.append(v[:6] + [0.0] * (6 - len(v[:6])))
                    elif m == "series_completed":
                        done = True
                if done:
                    break
        finally:
            try:
                self.ws.close()
            except Exception:
                pass
        if error or not bars:
            return None
        seen, rows = set(), []
        for t, o, h, l, c, vol in bars:
            if t in seen:
                continue
            seen.add(t)
            rows.append([datetime.datetime.fromtimestamp(float(t)), float(o), float(h), float(l), float(c),
                         float(vol or 0.0)])
        rows.sort(key=lambda r: r[0])
        df = pd.DataFrame(rows, columns=["datetime", "open", "high", "low", "close", "volume"]).set_index("datetime")
        df.insert(0, "symbol", value=full)
        return df
