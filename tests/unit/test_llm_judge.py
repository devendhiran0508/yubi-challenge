import io
import json

from auditor import llm_judge


def result():
    return {"review": [{"rule_id": "threat", "evidence": "x", "message": "Possible threat"}]}


def test_missing_ollama_does_not_crash_or_drop_cases():
    judge = llm_judge.OllamaJudge(url="http://127.0.0.1:1/none", timeout=1)
    out = judge.annotate(result())
    assert out["review"][0]["message"] == "Possible threat (LLM: no answer)"
    assert not judge.available


def test_disagreement_keeps_the_case_for_a_person(monkeypatch):
    reply = json.dumps({"response": '{"violation": false}'}).encode()
    monkeypatch.setattr(llm_judge.urllib.request, "urlopen",
                        lambda *a, **k: io.BytesIO(reply))
    out = llm_judge.OllamaJudge().annotate(result())
    assert len(out["review"]) == 1
    assert out["review"][0]["message"].endswith("(LLM: not a violation)")


def test_garbled_reply_is_no_answer(monkeypatch):
    reply = json.dumps({"response": "maybe"}).encode()
    monkeypatch.setattr(llm_judge.urllib.request, "urlopen",
                        lambda *a, **k: io.BytesIO(reply))
    assert llm_judge.OllamaJudge().opinion("abuse", "x") is None
