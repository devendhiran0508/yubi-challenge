"""HTTP service. It has no login, so run it on localhost only."""
import os
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from auditor import storage
from auditor.classifier.model import classify
from auditor.config import load_policy
from auditor.models import Call
from auditor.rules import run_rules


class Decision(BaseModel):
    decision: Literal["confirmed", "rejected"]


def create_app(db_path: str = storage.DEFAULT_DB) -> FastAPI:
    app = FastAPI(title="Voice Agent Auditor")
    policy = load_policy()

    @app.post("/audit")
    def audit(call: Call):
        flagged, review = classify(call, policy)
        result = {
            "call_id": call.call_id,
            "flagged": [v.model_dump(mode="json") for v in run_rules(call, policy) + flagged],
            "review": [v.model_dump(mode="json") for v in review],
        }
        with storage.connect(db_path) as db:
            storage.save(db, result)
        return result

    @app.get("/violations")
    def violations(rule_id: str | None = None,
                   kind: Literal["flagged", "review"] | None = None,
                   pending: bool = False,
                   limit: int = Query(100, ge=1, le=1000),
                   offset: int = Query(0, ge=0)):
        where, values = ["1=1"], []
        for column, value in (("rule_id", rule_id), ("kind", kind)):
            if value is not None:
                where.append(f"{column} = ?")  # column names are fixed above
                values.append(value)
        if pending:
            where.append("decision IS NULL")
        with storage.connect(db_path) as db:
            rows = db.execute(
                f"SELECT * FROM violations WHERE {' AND '.join(where)} "
                "ORDER BY id LIMIT ? OFFSET ?", [*values, limit, offset]).fetchall()
        return [dict(row) for row in rows]

    @app.post("/violations/{violation_id}/review")
    def review(violation_id: int, body: Decision):
        with storage.connect(db_path) as db:
            changed = db.execute("UPDATE violations SET decision = ? WHERE id = ?",
                                 (body.decision, violation_id)).rowcount
        if not changed:
            raise HTTPException(404, "No such violation")
        return {"id": violation_id, "decision": body.decision}

    @app.get("/summary")
    def summary():
        with storage.connect(db_path) as db:
            rows = db.execute("SELECT rule_id, kind, COUNT(*) AS count FROM violations "
                              "GROUP BY rule_id, kind ORDER BY rule_id, kind").fetchall()
            errors = db.execute("SELECT COUNT(*) FROM errors").fetchone()[0]
        return {"rules": [dict(row) for row in rows], "unaudited_calls": errors}

    return app


app = create_app(os.environ.get("AUDIT_DB", storage.DEFAULT_DB))
