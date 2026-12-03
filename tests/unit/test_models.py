from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml
from pydantic import ValidationError

from auditor.models import Call


def sample(**changes):
    data = {
        "call_id": "C1",
        "started_at": datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc),
        "customer": {"customer_id": "U1", "name": "Test User",
                     "amount_due": "10000.00", "due_date": "2026-12-10"},
        "turns": [{"speaker": "agent", "text": "Hello"}],
    }
    return {**data, **changes}


def test_valid_call_loads():
    assert Call.model_validate(sample()).call_id == "C1"


@pytest.mark.parametrize("changes", [
    {"started_at": datetime(2026, 12, 3, 10, 0)},  # no timezone
    {"turns": []},
    {"identity_verified_turn": 5},
    {"unknown_field": 1},
])
def test_bad_calls_are_rejected(changes):
    with pytest.raises(ValidationError):
        Call.model_validate(sample(**changes))


def test_policy_file_loads():
    path = Path(__file__).parents[2] / "config" / "policies.yaml"
    policy = yaml.safe_load(path.read_text(encoding="utf-8"))
    ZoneInfo(policy["calling_hours"]["timezone"])
    assert policy["classifier"]["review_threshold"] < policy["classifier"]["flag_threshold"]