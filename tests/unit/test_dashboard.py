from pathlib import Path

from streamlit.testing.v1 import AppTest

from auditor import storage

APP = str(Path(__file__).parents[2] / "src" / "auditor" / "dashboard.py")


def test_confirm_button_saves_decision(tmp_path, monkeypatch):
    db_path = str(tmp_path / "t.db")
    monkeypatch.setenv("AUDIT_DB", db_path)
    violation = {"call_id": "C1", "rule_id": "threat", "turn_index": 0,
                 "severity": "critical", "message": "Possible threat",
                 "evidence": "x", "confidence": 0.6}
    with storage.connect(db_path) as db:
        storage.save(db, {"flagged": [], "review": [violation]})

    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Confirm").click().run()

    with storage.connect(db_path) as db:
        assert db.execute("SELECT decision FROM violations").fetchone()[0] == "confirmed"


def test_empty_database_shows_hint(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB", str(tmp_path / "empty.db"))
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception and app.info
