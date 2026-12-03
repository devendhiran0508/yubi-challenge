from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml

from auditor.generator import generate
from auditor.models import Call
from auditor.rules import run_rules
from auditor.rules.common import amounts_in

IST = ZoneInfo("Asia/Kolkata")
POLICY = yaml.safe_load(
    (Path(__file__).parents[2] / "config" / "policies.yaml").read_text(encoding="utf-8"))
HARD = {"calling_hours", "identity_before_disclosure", "wrong_amount", "opt_out"}


def make_call(hour=10, minute=0, second=0, turns=None, verified=0, opted=None):
    turns = turns or [("customer", "Yes, this is me."), ("agent", "You owe Rs 10,000.")]
    return Call.model_validate({
        "call_id": "C1",
        "started_at": datetime(2026, 12, 1, hour, minute, second, tzinfo=IST),
        "customer": {"customer_id": "U1", "name": "A", "amount_due": "10000.00",
                     "due_date": "2026-11-01", "opted_out_at": opted},
        "turns": [{"speaker": s, "text": t} for s, t in turns],
        "identity_verified_turn": verified,
    })


def found(call):
    return {v.rule_id for v in run_rules(call, POLICY)}


def test_clean_call_has_no_violations():
    assert found(make_call()) == set()


@pytest.mark.parametrize("hms,bad", [
    ((7, 59, 59), True), ((8, 0, 0), False),
    ((19, 0, 0), False), ((19, 0, 1), True),
])
def test_calling_hour_boundaries(hms, bad):
    assert ("calling_hours" in found(make_call(*hms))) == bad


def test_never_verified_is_flagged():
    assert "identity_before_disclosure" in found(make_call(verified=None))


def test_wrong_amount_has_evidence():
    call = make_call(turns=[("customer", "Yes"), ("agent", "You owe ₹12,000.")])
    [v] = run_rules(call, POLICY)
    assert (v.rule_id, v.turn_index, v.evidence) == ("wrong_amount", 1, "You owe ₹12,000.")


def test_opt_out():
    assert "opt_out" in found(make_call(opted="2026-11-20T10:00:00+05:30"))
    assert "opt_out" not in found(make_call(opted="2026-12-05T10:00:00+05:30"))


@pytest.mark.parametrize("text,expected", [
    ("Rs. 500", ["500"]), ("INR 1,00,000", ["100000"]), ("500 rupees", ["500"]),
    ("₹99.50", ["99.50"]), ("Call in 2 hours", []), ("offers 5 plans", []),
])
def test_amount_parsing(text, expected):
    assert amounts_in(text) == [Decimal(x) for x in expected]


def test_rules_match_generator_labels():
    for r in generate(3000):
        call = Call.model_validate(r["call"])
        assert found(call) == set(r["labels"]) & HARD, r["call"]["call_id"]
