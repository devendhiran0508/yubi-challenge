"""Hard rules: deterministic checks that give the same answer every time."""
from auditor.models import Call, Violation
from auditor.rules.facts import wrong_amount
from auditor.rules.identity import identity_before_disclosure
from auditor.rules.optout import opt_out
from auditor.rules.timing import calling_hours

RULES = (calling_hours, identity_before_disclosure, wrong_amount, opt_out)


def run_rules(call: Call, policy: dict) -> list[Violation]:
    return [v for rule in RULES for v in rule(call, policy)]
