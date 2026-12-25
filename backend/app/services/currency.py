"""XCD/USD conversion with a configurable 2.70 peg and half-up rounding."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.models import Personality
from app.services.context import get_personality


TWOPLACES = Decimal("0.01")
SIXPLACES = Decimal("0.000001")


def money(value: float | int | str | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def rate(value: float | int | str | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(SIXPLACES, rounding=ROUND_HALF_UP)


def currency_settings(db: Session) -> dict:
    personality = get_personality(db)
    peg = rate(getattr(personality, "usd_to_xcd_peg", 2.70) or 2.70)
    return {
        "base_currency": (getattr(personality, "base_currency", None) or personality.currency or "XCD").upper(),
        "fx_mode": getattr(personality, "fx_mode", None) or "FIXED_PEG",
        "usd_to_xcd_peg": float(peg),
        "usd_to_xcd_buy": float(rate(getattr(personality, "usd_to_xcd_buy", 2.67) or 2.67)),
        "usd_to_xcd_sell": float(rate(getattr(personality, "usd_to_xcd_sell", 2.7169) or 2.7169)),
        "symbols": {"XCD": "EC$", "USD": "US$"},
    }


def fx_rate_to_base(currency: str, settings: dict, direction: str = "mid") -> Decimal:
    code = (currency or settings["base_currency"]).upper()
    base = settings["base_currency"]
    if code == base:
        return rate(1)
    mode = settings["fx_mode"]
    if mode == "CONFIGURED_SPREAD":
        usd_to_xcd = settings["usd_to_xcd_buy"] if direction == "buy" else settings["usd_to_xcd_sell"]
    else:
        usd_to_xcd = settings["usd_to_xcd_peg"]
    usd_to_xcd = rate(usd_to_xcd)
    if code == "USD" and base == "XCD":
        return usd_to_xcd
    if code == "XCD" and base == "USD":
        return rate(Decimal(1) / usd_to_xcd)
    return rate(1)


def to_base(amount: float, currency: str, settings: dict, direction: str = "mid") -> float:
    converted = money(Decimal(str(amount)) * fx_rate_to_base(currency, settings, direction))
    return float(converted)


def format_money(amount: float, currency: str) -> str:
    symbol = "EC$" if currency.upper() == "XCD" else "US$"
    return f"{symbol} {money(amount):.2f}"
