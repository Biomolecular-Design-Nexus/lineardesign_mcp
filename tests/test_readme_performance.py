"""README performance estimates must be in the right ballpark (BUG-Y).

The single-sequence figure was ~20x optimistic (0.003s vs ~0.06s end-to-end
including the python2 wrapper startup). Guard with a generous tolerance so
machine variance is tolerated but an order-of-magnitude error is not.
"""
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _documented_single_seconds():
    readme = (ROOT / "README.md").read_text()
    block = readme.split("### Performance Estimates", 1)[1]
    match = re.search(r"Single optimization:\s*~([0-9.]+)s", block)
    assert match, "no single-optimization figure in the Performance block"
    return float(match.group(1))


def _measured_single_seconds(runs=3):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "single_optimization.py"), "--protein", "MNDTEAI"],
            cwd=str(ROOT), capture_output=True, timeout=120,
        )
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def test_documented_single_estimate_is_within_tolerance():
    documented = _documented_single_seconds()
    measured = _measured_single_seconds()
    ratio = measured / documented
    assert 0.3 <= ratio <= 5.0, (
        f"README says {documented}s but measured {measured:.4f}s (ratio {ratio:.1f}x)"
    )


def test_tool_table_single_runtime_matches_the_estimate_block():
    readme = (ROOT / "README.md").read_text()
    table = re.search(r"\| `optimize_single_sequence` \|.*?\| ~([0-9.]+)s \|", readme)
    assert table, "no optimize_single_sequence runtime in the tool table"
    assert abs(float(table.group(1)) - _documented_single_seconds()) < 1e-9


def test_performance_block_states_its_measurement_basis():
    block = (ROOT / "README.md").read_text().split("### Performance Estimates", 1)[1]
    head = block[:400].lower()
    assert "measured" in head and ("end-to-end" in head or "startup" in head)
