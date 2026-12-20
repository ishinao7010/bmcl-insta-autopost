"""画像とキャプションに載せる文言を整える。"""
from __future__ import annotations

import re

_UNIT_WORDS = ("年収", "年俸", "月給", "日給", "時給")
_AMOUNT = re.compile(r"([\d,]+(?:\.\d+)?)\s*(万円|万|円)")
_RANGE_BOTH = re.compile(r"([\d,]+(?:\.\d+)?)\s*(万円|万|円)?\s*[〜~～\-－]\s*([\d,]+(?:\.\d+)?)\s*(万円|万|円)")
_RANGE = re.compile(r"^\s*[〜~～\-－ー]\s*")


def _fmt_amount(num: str, unit: str, keep_yen: bool = False) -> str:
    n = float(num.replace(",", ""))
    if unit == "円":
        if not keep_yen and n >= 100_000:
            man = n / 10_000
            return (f"{man:,.0f}" if man == int(man) else f"{man:,.1f}") + "万"
        return f"{n:,.0f}" + "円"
    return (f"{n:,.0f}" if n == int(n) else f"{n:,.1f}") + "万"


def salary_parts(label: str, main: str) -> dict:
    """給与を「単位・金額」に分ける。

    例: ("想定年収", "年収 1,800万円 〜 3,000万円") -> {"unit": "年収", "amount": "1,800万〜3,000万円"}
    金額が読み取れない場合（前職考慮・応相談など）は amount に原文を入れる。
    """
    text = main or ""
    unit = next((w for w in _UNIT_WORDS if w in text), "")
    if not unit:
        unit = {"想定年収": "年収", "日給": "日給", "月給": "月給", "時給": "時給"}.get(label, "給与")
    if unit == "年俸":
        unit = "年収"

    keep = unit == "時給"
    # 「1,400～2,500万円」のように前半の単位が省略された範囲
    mr = _RANGE_BOTH.search(text)
    if mr:
        u2 = mr.group(4)
        a1 = _fmt_amount(mr.group(1), mr.group(2) or u2, keep)
        a2 = _fmt_amount(mr.group(3), u2, keep)
        amount = f"{a1}〜{a2}"
        return {"unit": unit, "amount": amount + "円" if amount.endswith("万") else amount, "numeric": True}

    m1 = _AMOUNT.search(text)
    if not m1:
        return {"unit": unit, "amount": text or "応相談", "numeric": False}

    a1 = _fmt_amount(m1.group(1), m1.group(2), keep)
    rest = text[m1.end():]
    amount = a1
    rng = _RANGE.match(rest)
    if rng:
        m2 = _AMOUNT.match(rest[rng.end():])
        if m2:
            # 「1万〜12万円」の「1万」のように単位が省略されている場合は後ろに合わせる
            a2 = _fmt_amount(m2.group(1), m2.group(2), keep)
            amount = f"{a1}〜{a2}"
        else:
            amount = f"{a1}〜"
    # 末尾を「円」で締める（「12万」→「12万円」）
    if amount.endswith("万"):
        amount += "円"
    elif amount.endswith("万〜"):
        amount = amount[:-1] + "円〜"
    return {"unit": unit, "amount": amount, "numeric": True}


def truncate(s: str, n: int) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip("、。・ ") + "…"


def short_hours(hours: str) -> str:
    """勤務時間の代表値だけを短く取り出す（例: 10:00〜19:00）。"""
    h = hours.replace("：", ":")
    m = re.search(r"(\d{1,2})(?::(\d{2})|時)\s*[〜~～\-－]\s*(\d{1,2})(?::(\d{2})|時)", h)
    if not m:
        return truncate(hours, 24)
    s = f"{int(m.group(1))}:{m.group(2) or '00'}〜{int(m.group(3))}:{m.group(4) or '00'}"
    return s


def short_location(job) -> str:
    loc = re.sub(r"（.*?）", "", job.location).strip()
    return loc or job.prefecture
