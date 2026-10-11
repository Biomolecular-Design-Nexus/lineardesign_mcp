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
    """Best-of-N: the wall time is easily inflated by other load, so take the
    minimum, which is the closest estimate of the unloaded cost."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "single_optimization.py"), "--protein", "MNDTEAI"],
            cwd=str(ROOT), capture_output=True, timeout=120,
        )
        times.append(time.perf_counter() - start)
    return min(times)


def test_documented_single_estimate_is_within_tolerance():
    documented = _documented_single_seconds()
    measured = _measured_single_seconds()
    ratio = measured / documented
    assert 0.25 <= ratio <= 6.0, (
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


def _tool_table_runtimes():
    readme = (ROOT / "README.md").read_text()
    rows = {}
    for tool, value in re.findall(r"\| `([a-z_]+)` \|[^|]*\| ~([0-9.]+)s[^|]*\|", readme):
        rows[tool] = float(value)
    return rows


def _estimate_block():
    block = (ROOT / "README.md").read_text().split("### Performance Estimates", 1)[1]
    single = float(re.search(r"Single optimization:\s*~([0-9.]+)s", block).group(1))
    lam = float(re.search(r"Lambda tuning:\s*~([0-9.]+)s", block).group(1))
    codon = float(re.search(r"Codon optimization:\s*~([0-9.]+)s", block).group(1))
    per_sec = float(re.search(r"Batch processing:\s*~([0-9.]+) sequences/second", block).group(1))
    return {"optimize_single_sequence": single, "optimize_lambda_tuning": lam,
            "optimize_codon_usage": codon, "batch_per_seq": 1.0 / per_sec}


def test_tool_table_runtimes_agree_with_the_estimate_block():
    table = _tool_table_runtimes()
    est = _estimate_block()
    assert table["optimize_single_sequence"] == est["optimize_single_sequence"]
    assert table["optimize_lambda_tuning"] == est["optimize_lambda_tuning"]
    assert table["optimize_codon_usage"] == est["optimize_codon_usage"]
    assert abs(table["batch_process_small"] - est["batch_per_seq"]) <= 0.011


def test_features_batch_claim_is_a_true_lower_bound():
    readme = (ROOT / "README.md").read_text()
    claim = re.search(r"batch processing \(~?([0-9]+)\+? sequences/second[^)]*\)", readme)
    assert claim, "no batch-throughput claim in Features"
    lower_bound = int(claim.group(1))
    per_sec = 1.0 / _estimate_block()["batch_per_seq"]
    assert lower_bound <= per_sec, (
        f"Features claims {lower_bound}+ seq/s but the estimate block implies only {per_sec:.1f}"
    )


def test_performance_guidance_is_length_aware():
    """BUG-AE: a 238 aa sequence takes ~25s, not the short-peptide ~0.06s."""
    readme = (ROOT / "README.md").read_text()
    block = readme.split("### Performance Estimates", 1)[1].split("## ", 1)[0]
    assert re.search(r"\b(length|aa|amino)\b", block.lower()), (
        "Performance Estimates never mentions how runtime scales with length"
    )
    sync = readme.split("### When to Use Sync API", 1)[1].split("###", 1)[0]
    assert "any size" not in sync.lower(), "still claims 'Any size, instant results'"
    assert re.search(r"\b(length|aa)\b", sync.lower()), (
        "When-to-Use guidance ignores sequence length"
    )
