from datetime import time
from zoneinfo import ZoneInfo

from auditor.models import Call, Violation
from auditor.rules.common import violation


def calling_hours(call: Call, policy: dict) -> list[Violation]:
    hours = policy["calling_hours"]
    local = call.started_at.astimezone(ZoneInfo(hours["timezone"]))
    if time.fromisoformat(hours["start"]) <= local.time() <= time.fromisoformat(hours["end"]):
        return []
    return [violation(call, policy, "calling_hours",
                      f"Call started at {local:%H:%M:%S}, outside "
                      f"{hours['start']}-{hours['end']}")]
