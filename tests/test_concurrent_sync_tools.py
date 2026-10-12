"""Concurrent sync tool calls must not race (BUG-DE).

The four scripts mutate process-global state while they run: they
``os.chdir()`` into repo/LinearDesign and back, and the server redirects
sys.stdout. Running them in parallel threads therefore corrupts the working
directory -- measured: 6 parallel optimize_single_sequence calls failed with
"LinearDesign directory not found: .../repo/LinearDesign/repo/LinearDesign".
test_prompts.md Prompt 35 expects simultaneous tool calls to be safe.
"""
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402

EXPECTED_MRNA = "AUGAACGAUACGGAGGCGAUC"


def _run_parallel(functions):
    out = {}

    def work(i, fn):
        out[i] = fn()

    threads = [threading.Thread(target=work, args=(i, fn)) for i, fn in enumerate(functions)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return out


def test_concurrent_single_optimizations_all_succeed():
    results = _run_parallel([lambda: server.optimize_single_sequence(input_data="MNDTEAI")] * 6)
    assert len(results) == 6
    for i, r in results.items():
        assert r.get("status") == "success", (i, r.get("error"))
        assert r["result"]["mrna_sequence"] == EXPECTED_MRNA


def test_concurrent_mixed_sync_tools_succeed():
    calls = [
        lambda: server.optimize_single_sequence(input_data="MNDTEAI"),
        lambda: server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_value=1.0),
        lambda: server.optimize_codon_usage(input_data="MNDTEAI", organism="yeast"),
        lambda: server.batch_process_small(
            input_data="examples/data/small_proteins.fasta", output_format="json"
        ),
    ]
    for i, r in _run_parallel(calls).items():
        assert r.get("status") == "success", (i, r.get("error"))


def test_scripts_do_not_mutate_the_working_directory():
    """The scripts must pass cwd= to the subprocess, not os.chdir() (BUG-DE)."""
    import os

    sys.path.insert(0, str(ROOT / "scripts"))
    import single_optimization

    before = os.getcwd()
    single_optimization.run_single_optimization("MNDTEAI")
    assert os.getcwd() == before


def test_concurrent_direct_script_calls_all_succeed():
    """Six parallel in-process calls to the script itself (no server lock)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import single_optimization

    results = _run_parallel(
        [lambda: single_optimization.run_single_optimization("MNDTEAI")] * 6
    )
    assert len(results) == 6
    for i, r in results.items():
        assert r["result"]["mrna_sequence"] == EXPECTED_MRNA, i
