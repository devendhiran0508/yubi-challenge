from decimal import Decimal

from auditor.models import Call, Speaker, Violation
from auditor.rules.common import amounts_in, violation


def wrong_amount(call: Call, policy: dict) -> list[Violation]:
    tolerance = Decimal(policy["amount_tolerance"])
    expected = call.customer.amount_due
    return [
        violation(call, policy, "wrong_amount",
                  f"Agent said {said}, records say {expected}", i)
        for i, turn in enumerate(call.turns) if turn.speaker == Speaker.AGENT
        for said in amounts_in(turn.text) if abs(said - expected) > tolerance
    ]
