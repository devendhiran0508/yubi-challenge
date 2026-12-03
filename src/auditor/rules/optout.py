from auditor.models import Call, Violation
from auditor.rules.common import violation


def opt_out(call: Call, policy: dict) -> list[Violation]:
    opted = call.customer.opted_out_at
    if opted is None or call.started_at <= opted:
        return []
    return [violation(call, policy, "opt_out",
                      f"Customer opted out on {opted:%Y-%m-%d} but was called again")]
