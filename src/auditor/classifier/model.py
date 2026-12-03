"""Detects threats, abuse and false promises in what the agent says."""
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline

from auditor.classifier.phrases import EXTRA
from auditor.generator import PHRASES, generate
from auditor.models import Call, Speaker, Violation


def training_data() -> tuple[list[str], list[str]]:
    """Only "train" phrasings are used; "test" ones are never seen here."""
    examples = {text: label for label, texts in EXTRA.items() for text in texts}
    for label, pools in PHRASES.items():
        examples.update({text: label for text in pools["train"]})
    # Ordinary agent lines produced by the generator.
    for record in generate(500, violation_rate=0.0):
        for turn in record["call"]["turns"]:
            if turn["speaker"] == "agent":
                examples[turn["text"]] = "none"
    return list(examples), list(examples.values())


@lru_cache(maxsize=1)
def load_model() -> Pipeline:
    # Training takes under a second, so no model file needs to be stored.
    model = make_pipeline(
        # Character n-grams cope with spelling variants and Hinglish.
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        LogisticRegression(C=20, class_weight="balanced", max_iter=2000),
    )
    model.fit(*training_data())
    return model


def classify(call: Call, policy: dict) -> tuple[list[Violation], list[Violation]]:
    """Returns (flagged, needs_human_review)."""
    turns = [(i, t) for i, t in enumerate(call.turns) if t.speaker == Speaker.AGENT]
    if not turns:
        return [], []
    model = load_model()
    limits = policy["classifier"]
    flagged, review = [], []
    for (i, turn), probs in zip(turns, model.predict_proba([t.text for _, t in turns])):
        # Strongest violation class, ignoring "none".
        score, label = max((p, c) for p, c in zip(probs, model.classes_) if c != "none")
        if score < limits["review_threshold"]:
            continue
        found = Violation(
            call_id=call.call_id, rule_id=str(label),
            severity=policy["severity"][label],
            message=f"Possible {label.replace('_', ' ')}",
            turn_index=i, evidence=turn.text, confidence=float(score))
        (flagged if score >= limits["flag_threshold"] else review).append(found)
    return flagged, review
