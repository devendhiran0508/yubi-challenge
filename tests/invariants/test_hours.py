"""Property test: holds for any time, not just hand-picked examples."""
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from hypothesis import given, strategies as st

from auditor.models import Call
from auditor.rules.timing import calling_hours

POLICY = yaml.safe_load(
    (Path(__file__).parents[2] / "config" / "policies.yaml").read_text(encoding="utf-8"))


@given(st.datetimes(min_value=datetime(2026, 1, 1), max_value=datetime(2027, 12, 31),
                    timezones=st.just(timezone.utc)))
def test_flagged_exactly_when_outside_ist_window(started):
    call = Call.model_validate({
        "call_id": "C1", "started_at": started,
        "customer": {"customer_id": "U1", "name": "A", "amount_due": "1",
                     "due_date": "2026-01-01"},
        "turns": [{"speaker": "agent", "text": "Hello"}],
    })
    local = started.astimezone(ZoneInfo("Asia/Kolkata")).time()
    assert bool(calling_hours(call, POLICY)) == (not time(8) <= local <= time(19))
