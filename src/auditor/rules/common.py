"""Helpers shared by the rules."""
import re
from decimal import Decimal

from auditor.models import Call, Violation

_NUMBER = r"(\d[\d,]*(?:\.\d+)?)(?:\s*(k|thousand|lakhs?|crores?)\b)?"
_SCALE = {"": 1, "k": 1_000, "thousand": 1_000, "lakh": 100_000, "crore": 10_000_000}
# Matches "Rs 500", "inr1,000", "₹500", "500 rupees", "Rs 12k" and "Rs 1.5 lakh".
_MONEY = re.compile(
    rf"(?:(?<![a-z])(?:rs|inr)(?![a-z])\.?|₹)\s*{_NUMBER}|{_NUMBER}\s*(?:rupees\b|rs\b)",
    re.IGNORECASE,
)


def amounts_in(text: str) -> list[Decimal]:
    amounts = []
    for before, before_unit, after, after_unit in _MONEY.findall(text):
        unit = (before_unit or after_unit).lower().removesuffix("s")
        amounts.append(Decimal((before or after).replace(",", "")) * _SCALE[unit])
    return amounts


def violation(call: Call, policy: dict, rule_id: str, message: str,
              turn_index: int | None = None) -> Violation:
    return Violation(
        call_id=call.call_id,
        rule_id=rule_id,
        severity=policy["severity"][rule_id],
        message=message,
        turn_index=turn_index,
        evidence="" if turn_index is None else call.turns[turn_index].text,
    )
