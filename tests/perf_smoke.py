#!/usr/bin/env python3
"""Reproducible performance smoke measurement (not a CI gate).

Prints end-to-end figures for the four documented operations. Each number
includes the Python 2 wrapper startup, so single/few-sequence calls are
startup-dominated. Run with: ./env/bin/python tests/perf_smoke.py
"""
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
FIXTURES = {
    "single (1 seq)": (["scripts/single_optimization.py", "--protein", "MNDTEAI"], 1),
    "lambda (2 seq x 3 lam)": (["scripts/lambda_optimization.py", "--sequences",
                                "MNDTEAI,MLDQVNKLKYPEVSLT", "--lambda-range", "0", "2", "1"], 6),
    "codon (1 seq x 2 org)": (["scripts/codon_usage_optimization.py", "--protein",
                               "MNDTEAI", "--compare-organisms"], 2),
    "batch (2 seq)": (["scripts/batch_processing.py", "--input",
                       "examples/data/small_proteins.fasta", "--format", "json"], 2),
}


def measure(args, runs=3):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run([PY, *args], cwd=str(ROOT), capture_output=True, timeout=600)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def main():
    print("median of 3 runs, end-to-end incl. python2 wrapper startup\n")
    for label, (args, units) in FIXTURES.items():
        median = measure(args)
        print(f"{label:26s} {median:.4f}s total -> {median / units:.4f}s per unit ({units} units)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
