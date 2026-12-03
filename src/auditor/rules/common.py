"""Helpers shared by the rules."""
import re
from decimal import Decimal

from auditor.models import Call, Violation

_NUMBER = r"(\d[\d,]*(?:\.\d+)?)"
# Matches "Rs 500", "INR 1,000", "₹500" and "500 rupees".
_MONEY = re.compile(
    rf"(?:\brs\b\.?|\binr\b|₹)\s*{_NUMBER}|{_NUMBER}\s*(?:rupees\b|rs\b)",
    re.IGNORECASE,
)


def amounts_in(text: str) -> list[Decimal]:
    return [Decimal((a or b).replace(",", "")) for a, b in _MONEY.findall(text)]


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
