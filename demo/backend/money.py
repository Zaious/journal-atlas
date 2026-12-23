"""A publication-fee budget, in whatever currency the author wrote it.

The corpus records fees in US dollars, so a budget has to be compared in US
dollars. Until 2026-12-22 the number was used as it stood: NT$30,000 became
USD 30,000 and no fee was ever too high. The conversion uses exchange_rates.json,
a small table with its date and its two official sources; it is a rough
comparison, not a quote, and the reader is always shown the original amount, the
result and the date. Update the table by copying the figures of a later day.

A currency that is not in the table is never guessed: the budget is then not
applied, and the reader is told so.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

RATES = json.loads((Path(__file__).resolve().parent / "exchange_rates.json").read_text(encoding="utf-8"))
RATE_DATE: str = RATES["date"]

# US dollars for one unit of each currency.
USD_PER_UNIT: dict[str, float] = {
    "USD": 1.0,
    "EUR": RATES["per_eur"]["USD"],
    **{code: RATES["per_eur"]["USD"] / rate for code, rate in RATES["per_eur"].items() if code != "USD"},
    **{code: 1 / rate for code, rate in RATES["per_usd"].items()},
}

# Names and signs that mean one currency only. "yuan", "kr" or "dollars
# (Canada or Australia)" do not, so they are absent and stay unknown. A bare
# "$" is read as US dollars, which is also what the extraction prompt says.
_ALIASES = {
    "$": "USD", "us$": "USD", "usd$": "USD", "dollar": "USD", "dollars": "USD", "us dollar": "USD", "us dollars": "USD",
    "u.s. dollars": "USD", "american dollars": "USD", "美元": "USD", "美金": "USD",
    "nt$": "TWD", "nt": "TWD", "ntd": "TWD", "ntd$": "TWD", "new taiwan dollar": "TWD", "new taiwan dollars": "TWD",
    "taiwan dollars": "TWD", "taiwanese dollars": "TWD", "新台幣": "TWD", "新臺幣": "TWD", "台幣": "TWD", "臺幣": "TWD",
    "£": "GBP", "pound": "GBP", "pounds": "GBP", "pound sterling": "GBP", "pounds sterling": "GBP", "sterling": "GBP",
    "british pounds": "GBP", "quid": "GBP", "英鎊": "GBP",
    "€": "EUR", "euro": "EUR", "euros": "EUR", "歐元": "EUR",
    "swiss franc": "CHF", "swiss francs": "CHF", "瑞士法郎": "CHF",
    "yen": "JPY", "japanese yen": "JPY", "日圓": "JPY", "日元": "JPY", "日幣": "JPY",
    "rmb": "CNY", "renminbi": "CNY", "chinese yuan": "CNY", "人民幣": "CNY", "人民币": "CNY",
    "hk$": "HKD", "hong kong dollar": "HKD", "hong kong dollars": "HKD", "港幣": "HKD", "港元": "HKD",
    "won": "KRW", "korean won": "KRW", "₩": "KRW", "韓元": "KRW", "韓圜": "KRW",
    "a$": "AUD", "au$": "AUD", "australian dollar": "AUD", "australian dollars": "AUD",
    "c$": "CAD", "ca$": "CAD", "canadian dollar": "CAD", "canadian dollars": "CAD",
    "nz$": "NZD", "new zealand dollars": "NZD", "s$": "SGD", "singapore dollars": "SGD",
    "rupee": "INR", "rupees": "INR", "indian rupees": "INR", "₹": "INR",
    "swedish kronor": "SEK", "norwegian kroner": "NOK", "danish kroner": "DKK", "zloty": "PLN", "złoty": "PLN",
    "real": "BRL", "reais": "BRL", "r$": "BRL", "rand": "ZAR", "turkish lira": "TRY", "₺": "TRY",
}


def currency_code(raw: str | None) -> str | None:
    """The ISO code of a currency the table knows, or None."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if text.upper() in USD_PER_UNIT:
        return text.upper()
    return _ALIASES.get(text.lower())


def to_usd(amount: float, code: str | None) -> int | None:
    """Whole US dollars, or None for a currency that is not in the table."""
    rate = USD_PER_UNIT.get(code or "")
    return None if rate is None else round(amount * rate)


# "No budget for open-access fees", in the two languages of the site. Not "no
# budget limit", and not money for the research itself.
_NO_BUDGET = re.compile(
    r"\bno (?:[\w-]+ ){0,4}budget\b(?! (?:limit|constraint|cap|restriction|issue|problem|concern))"
    r"|\b(?:cannot|can't|can not|unable to) (?:pay|afford) (?:[\w-]+ ){0,4}(?:fees?|apcs?|charges?)\b"
    r"|(?<![還尚])(?:沒有?|無|零)(?![訂定設決提說想])(?:[^，。；、,.;\n]{0,12}(?:費用?|APC|出版|刊登|投稿|開放取用|開放近用)的? *)?預算(?!的?(?:限制|上限|問題|壓力|考量|規劃))"
    r"|(?:付不[出起]|無法支付|不能支付|負擔不起)[^，。；、,.;\n]{0,8}(?:費|APC)", re.IGNORECASE)


def says_no_budget(text: str) -> bool:
    return _NO_BUDGET.search(text) is not None


def read_budget(amount: float | None, currency: str | None) -> dict | None:
    """{"amount", "currency", "usd", "rate_date"} as the page shows it, or None
    when no budget was given. `usd` is None when the currency is not known; for
    US dollars nothing is converted, so there is no `rate_date`. Nothing is
    nothing in every currency, so a budget of 0 needs none."""
    if amount is None:
        return None
    if amount == int(amount):
        amount = int(amount)
    code = currency_code(currency)
    if amount == 0:
        return {"amount": 0, "currency": code or "USD", "usd": 0, "rate_date": None}
    if code is None:
        shown = (currency or "").strip()[:20] or None
        return {"amount": amount, "currency": shown, "usd": None, "rate_date": None}
    return {"amount": amount, "currency": code, "usd": to_usd(amount, code),
            "rate_date": None if code == "USD" else RATE_DATE}
