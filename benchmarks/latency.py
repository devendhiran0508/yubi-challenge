"""Per-call audit latency in one process.

Usage: python benchmarks/latency.py
"""
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from auditor.classifier.model import load_model  # noqa: E402
from auditor.config import load_policy  # noqa: E402
from auditor.generator import generate  # noqa: E402
from auditor.pipeline import audit_line  # noqa: E402

policy = load_policy()
load_model()  # training time is not part of per-call latency
times = []
for number, record in enumerate(generate(5000)):
    line = json.dumps(record)
    start = time.perf_counter()
    audit_line((number, line), policy)
    times.append((time.perf_counter() - start) * 1000)
q = statistics.quantiles(times, n=100)
print(f"{len(times)} calls: p50 {q[49]:.2f} ms, p95 {q[94]:.2f} ms, p99 {q[98]:.2f} ms")
