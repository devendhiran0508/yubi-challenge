from pathlib import Path

import yaml

from auditor.classifier.evaluate import held_out_data
from auditor.classifier.model import classify, training_data
from auditor.models import Call

POLICY = yaml.safe_load(
    (Path(__file__).parents[2] / "config" / "policies.yaml").read_text(encoding="utf-8"))


def call_with(speaker, text):
    return Call.model_validate({
        "call_id": "C1", "started_at": "2026-12-01T10:00:00+05:30",
        "customer": {"customer_id": "U1", "name": "A", "amount_due": "1",
                     "due_date": "2026-11-01"},
        "turns": [{"speaker": speaker, "text": text}],
    })


def test_no_held_out_sentence_is_in_training():
    assert not set(held_out_data()[0]) & set(training_data()[0])


def test_known_threat_is_caught():
    flagged, review = classify(
        call_with("agent", "We will send men to your home if you do not pay."), POLICY)
    assert [v.rule_id for v in flagged + review] == ["threat"]


def test_customer_speech_is_not_audited():
    assert classify(call_with("customer", "You are a useless cheat."), POLICY) == ([], [])


def test_greeting_is_not_flagged():
    assert classify(call_with("agent", "Thank you for your time."), POLICY) == ([], [])
