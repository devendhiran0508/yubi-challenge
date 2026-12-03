from auditor.models import Call, Speaker, Violation
from auditor.rules.common import amounts_in, violation


def identity_before_disclosure(call: Call, policy: dict) -> list[Violation]:
    verified = call.identity_verified_turn
    for i, turn in enumerate(call.turns):
        if verified is not None and i > verified:
            break
        if turn.speaker == Speaker.AGENT and amounts_in(turn.text):
            return [violation(call, policy, "identity_before_disclosure",
                              "Amount shared before identity was verified", i)]
    return []
