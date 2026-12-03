from auditor.generator import PHRASES, VIOLATIONS, generate


def test_same_seed_gives_same_data():
    assert list(generate(50, seed=1)) == list(generate(50, seed=1))


def test_every_violation_and_clean_calls_appear():
    records = list(generate(2000))
    assert {l for r in records for l in r["labels"]} == set(VIOLATIONS)
    assert any(not r["labels"] for r in records)


def test_train_and_test_phrases_do_not_overlap():
    for pools in PHRASES.values():
        assert not set(pools["train"]) & set(pools["test"])


def test_identity_label_matches_transcript_order():
    for r in generate(500):
        call = r["call"]
        first_money = next(i for i, t in enumerate(call["turns"])
                           if "Rs " in t["text"] or "INR " in t["text"])
        early = first_money < call["identity_verified_turn"]
        assert early == ("identity_before_disclosure" in r["labels"])