"""Audits every call with the hard rules and the classifier.

Usage: python -m auditor.pipeline data/sample_calls.jsonl
"""
import argparse
import json
import os
import time
from collections import Counter
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from auditor.classifier.model import classify, load_model
from auditor.config import load_policy
from auditor.ingest import parse, read_lines
from auditor.llm_judge import OllamaJudge
from auditor.rules import run_rules

TEXT_RULES = {"threat", "abuse", "false_promise"}


def audit_line(item: tuple[int, str], policy: dict) -> dict:
    number, line = item
    try:
        call, record = parse(line)
        flagged, review = classify(call, policy)
        flagged = run_rules(call, policy) + flagged
    except Exception as error:  # one bad call must not stop the other 99,999
        # An unaudited call is reported, never silently treated as clean.
        return {"line": number, "error": f"{type(error).__name__}: {error}"}
    return {
        "call_id": call.call_id,
        "flagged": [v.model_dump(mode="json") for v in flagged],
        "review": [v.model_dump(mode="json") for v in review],
        "labels": record.get("labels"),
        "split": record.get("split"),
    }


def audit_file(path: str, policy: dict, workers: int):
    work = partial(audit_line, policy=policy)
    if workers <= 1:
        yield from map(work, read_lines(path))
        return
    with Pool(workers, initializer=load_model) as pool:
        # imap keeps results in input order, so output is reproducible.
        yield from pool.imap(work, read_lines(path), chunksize=200)


class Scores:
    """Precision and recall against the synthetic labels."""

    def __init__(self):
        self.tp, self.fp, self.fn, self.review = Counter(), Counter(), Counter(), Counter()

    def add(self, result: dict):
        if result["labels"] is None:
            return
        truth = set(result["labels"])
        flagged = {v["rule_id"] for v in result["flagged"]}
        review = {v["rule_id"] for v in result["review"]} - flagged
        # Text rules are scored only on wording kept out of training.
        if result["split"] != "test":
            truth -= TEXT_RULES
            flagged -= TEXT_RULES
            review -= TEXT_RULES
        self.tp.update(truth & flagged)
        self.fp.update(flagged - truth)
        self.fn.update(truth - flagged)
        self.review.update(truth & review)

    def table(self) -> str:
        rows = [f"{'rule':<28}{'precision':>10}{'recall':>8}{'in review':>11}"]
        for rule in sorted(set(self.tp) | set(self.fp) | set(self.fn)):
            tp, fp, fn = self.tp[rule], self.fp[rule], self.fn[rule]
            precision = f"{tp / (tp + fp):.2f}" if tp + fp else "-"
            recall = f"{tp / (tp + fn):.2f}" if tp + fn else "-"
            rows.append(f"{rule:<28}{precision:>10}{recall:>8}{self.review[rule]:>11}")
        return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("--out", default="out/results.jsonl")
    # More than 4 was slower and used more memory in our benchmark.
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--llm", action="store_true",
                        help="ask a local Ollama model about review cases")
    args = parser.parse_args()
    judge = OllamaJudge() if args.llm else None

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    scores, totals, start = Scores(), Counter(), time.perf_counter()
    with out.open("w", encoding="utf-8") as f:
        for result in audit_file(args.input, load_policy(), args.workers):
            if judge:
                judge.annotate(result)
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
            totals["calls"] += 1
            if "error" in result:
                totals["errors"] += 1
                continue
            totals["flagged"] += bool(result["flagged"])
            totals["review only"] += bool(result["review"] and not result["flagged"])
            scores.add(result)
    seconds = time.perf_counter() - start

    print(f"Audited {totals['calls']} calls in {seconds:.1f}s with {args.workers} workers")
    print(f"Flagged: {totals['flagged']}  Review only: {totals['review only']}  "
          f"Errors: {totals['errors']}")
    print(scores.table())
    print(f"Details written to {out}")


if __name__ == "__main__":
    main()
