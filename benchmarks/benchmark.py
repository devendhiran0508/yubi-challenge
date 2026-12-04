"""Times a large audit and samples memory across all processes.

Usage: python benchmarks/benchmark.py --count 100000
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import psutil

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from auditor.generator import generate  # noqa: E402


def tree_memory(process: psutil.Process) -> int:
    total = 0
    try:
        for p in [process, *process.children(recursive=True)]:
            total += p.memory_info().rss
    except psutil.NoSuchProcess:
        pass
    return total


def run(data: Path, workers: int) -> tuple[float, float]:
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    start = time.perf_counter()
    child = subprocess.Popen(
        [sys.executable, "-m", "auditor.pipeline", str(data),
         "--workers", str(workers), "--out", "out/bench_results.jsonl"],
        env=env, stdout=subprocess.DEVNULL)
    monitor, peak = psutil.Process(child.pid), 0
    while child.poll() is None:
        peak = max(peak, tree_memory(monitor))
        time.sleep(0.1)
    if child.returncode:
        raise SystemExit(f"pipeline failed with code {child.returncode}")
    return time.perf_counter() - start, peak / 1e6


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=100000)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 4, os.cpu_count()])
    args = parser.parse_args()

    data = Path("out/bench_calls.jsonl")
    data.parent.mkdir(exist_ok=True)
    with data.open("w", encoding="utf-8") as f:
        for record in generate(args.count):
            f.write(json.dumps(record) + "\n")

    print(f"{platform.system()} {platform.release()}, {os.cpu_count()} logical CPUs, "
          f"{psutil.virtual_memory().total / 1e9:.1f} GB RAM, {args.count} calls")
    print(f"{'workers':>8}{'seconds':>9}{'calls/s':>9}{'peak MB':>9}")
    for workers in dict.fromkeys(args.workers):
        seconds, peak = run(data, workers)
        print(f"{workers:>8}{seconds:>9.1f}{args.count / seconds:>9.0f}{peak:>9.0f}")


if __name__ == "__main__":
    main()
