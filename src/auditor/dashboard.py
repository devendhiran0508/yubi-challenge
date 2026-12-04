"""Review screen for a human auditor.

Run: streamlit run src/auditor/dashboard.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # find "auditor"

import streamlit as st

from auditor import storage

DB = os.environ.get("AUDIT_DB", storage.DEFAULT_DB)
PAGE = 20


def query(sql: str, values=()) -> list[dict]:
    with storage.connect(DB) as db:
        return [dict(row) for row in db.execute(sql, values).fetchall()]


def decide(violation_id: int, decision: str):
    with storage.connect(DB) as db:
        db.execute("UPDATE violations SET decision = ? WHERE id = ?",
                   (decision, violation_id))


st.set_page_config(page_title="Voice Agent Auditor", layout="wide")
st.title("Voice Agent Auditor")

counts = query(
    "SELECT rule_id AS rule, SUM(kind='flagged') AS flagged,"
    " SUM(kind='review') AS needs_review,"
    " IFNULL(SUM(decision='confirmed'), 0) AS confirmed,"
    " IFNULL(SUM(decision='rejected'), 0) AS rejected"
    " FROM violations GROUP BY rule_id ORDER BY rule_id")
unaudited = query("SELECT COUNT(*) AS n FROM errors")[0]["n"]

if unaudited:
    st.error(f"{unaudited} calls could not be audited. Do not treat them as clean.")
if not counts:
    st.info("No violations stored. Load results with: python -m auditor.storage out/results.jsonl")
    st.stop()

a, b, c = st.columns(3)
a.metric("Flagged", sum(r["flagged"] for r in counts))
b.metric("Needs review", sum(r["needs_review"] for r in counts))
c.metric("Unaudited calls", unaudited)
st.dataframe(counts, hide_index=True)

st.subheader("Cases waiting for a decision")
left, right = st.columns(2)
rule = left.selectbox("Rule", ["all", *[r["rule"] for r in counts]])
kind = right.selectbox("Type", ["all", "review", "flagged"])

where, values = ["decision IS NULL"], []
if rule != "all":
    where.append("rule_id = ?")
    values.append(rule)
if kind != "all":
    where.append("kind = ?")
    values.append(kind)
clause = " AND ".join(where)

total = query(f"SELECT COUNT(*) AS n FROM violations WHERE {clause}", values)[0]["n"]
st.caption(f"{total} waiting, showing up to {PAGE}, most severe first")

rows = query(
    f"SELECT * FROM violations WHERE {clause} ORDER BY CASE severity"
    " WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, id"
    f" LIMIT {PAGE}", values)
for row in rows:
    with st.container(border=True):
        st.markdown(f"**{row['call_id']}** · {row['rule_id']} · {row['severity']} · "
                    f"{row['kind']} · confidence {row['confidence']:.2f}")
        # st.text shows transcript content literally, never as markup.
        st.text(row["message"])
        if row["evidence"]:
            st.text(f"Turn {row['turn_index']}: {row['evidence']}")
        yes, no, _ = st.columns([1, 1, 6])
        yes.button("Confirm", key=f"y{row['id']}", on_click=decide,
                   args=(row["id"], "confirmed"))
        no.button("Reject", key=f"n{row['id']}", on_click=decide,
                  args=(row["id"], "rejected"))
