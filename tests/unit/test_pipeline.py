import json

from auditor.config import load_policy
from auditor.generator import generate
from auditor.pipeline import audit_file


def write(tmp_path, lines):
    path = tmp_path / "calls.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


def test_bad_line_is_reported_and_others_still_audited(tmp_path):
    good = json.dumps(next(generate(1)))
    results = list(audit_file(write(tmp_path, [good, "not json", good]), load_policy(), 1))
    assert ["error" in r for r in results] == [False, True, False]


def test_parallel_matches_single_process(tmp_path):
    path = write(tmp_path, [json.dumps(r) for r in generate(300)])
    policy = load_policy()
    assert list(audit_file(path, policy, 1)) == list(audit_file(path, policy, 2))
