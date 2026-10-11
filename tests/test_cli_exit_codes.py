"""Exit codes are a machine contract: failures must be rc != 0 (R17).

Covers bad input, an unreachable upstream (--repo-path), missing required
arguments, and the aggregator's total/partial-failure behaviour.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FASTA = ROOT / "examples/data/small_proteins.fasta"

BAD_INPUT = [
    ("single_optimization.py", ["--protein", "XYZ123"]),
    ("lambda_optimization.py", ["--sequences", "XYZ123", "--lambda", "1"]),
    ("codon_usage_optimization.py", ["--protein", "XYZ123", "--organism", "human"]),
    ("batch_processing.py", ["--input", str(ROOT / "examples/data/does_not_exist.fasta")]),
]

UPSTREAM_DOWN = [
    ("single_optimization.py", ["--protein", "MNDTEAI", "--repo-path", "/nonexistent_repo"]),
    ("lambda_optimization.py", ["--sequences", "MNDTEAI", "--lambda", "1", "--repo-path", "/nonexistent_repo"]),
    ("codon_usage_optimization.py", ["--protein", "MNDTEAI", "--organism", "human", "--repo-path", "/nonexistent_repo"]),
    ("batch_processing.py", ["--input", str(FASTA), "--repo-path", "/nonexistent_repo"]),
]


def _run(script, args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / script), *args],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300,
    )


@pytest.mark.parametrize("script,args", BAD_INPUT, ids=[s for s, _ in BAD_INPUT])
def test_bad_input_exits_non_zero(script, args):
    proc = _run(script, args)
    assert proc.returncode != 0, proc.stdout[-500:]


@pytest.mark.parametrize("script,args", UPSTREAM_DOWN, ids=[s for s, _ in UPSTREAM_DOWN])
def test_unreachable_upstream_exits_non_zero(script, args):
    proc = _run(script, args)
    assert proc.returncode != 0, proc.stdout[-500:]


@pytest.mark.parametrize("script,args", BAD_INPUT, ids=[s for s, _ in BAD_INPUT])
def test_missing_required_arguments_exit_two(script, args):
    proc = _run(script, [])
    assert proc.returncode == 2, proc.stdout[-500:]


def _load_aggregator():
    spec = importlib.util.spec_from_file_location("agg", ROOT / "tests" / "run_integration_tests.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_aggregator_exits_non_zero_when_tests_fail(monkeypatch):
    agg = _load_aggregator()
    monkeypatch.setattr(agg.MCPTestRunner, "run_all_tests",
                        lambda self: {"summary": {"ready_for_production": False, "tests": {}}})
    with pytest.raises(SystemExit) as exc:
        agg.main()
    assert exc.value.code == 1


def test_aggregator_returns_zero_when_everything_passes(monkeypatch):
    agg = _load_aggregator()
    monkeypatch.setattr(agg.MCPTestRunner, "run_all_tests",
                        lambda self: {"summary": {"ready_for_production": True, "tests": {}}})
    assert agg.main() == 0


def test_integration_runner_exits_zero_when_all_tests_pass():
    """BUG-AM: run_all_tests() used to return None, so the runner always exited 1."""
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "run_integration_tests.py")],
        cwd=str(ROOT), capture_output=True, text=True, timeout=900,
    )
    assert proc.returncode == 0, proc.stdout[-2000:]
    assert "Ready for Production: ✅ Yes" in proc.stdout


def test_aux_test_script_runs_clean():
    """BUG-AN: tests/test_mcp.py pointed sys.path at tests/src, not src/."""
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "test_mcp.py")],
        cwd=str(ROOT), capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, proc.stdout[-2000:]


# --- extended matrix: config/flag errors must also be non-zero ---------------

EXTRA = [
    ("single_optimization.py", ["--protein", "MNDTEAI"]),
    ("lambda_optimization.py", ["--sequences", "MNDTEAI", "--lambda", "1"]),
    ("codon_usage_optimization.py", ["--protein", "MNDTEAI", "--organism", "human"]),
    ("batch_processing.py", ["--input", str(FASTA)]),
]


@pytest.mark.parametrize("script,ok", EXTRA, ids=[s for s, _ in EXTRA])
def test_config_and_flag_errors_exit_non_zero(script, ok, tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text('{"not":"json"')

    malformed = _run(script, [*ok, "--config", str(broken)])
    assert malformed.returncode != 0, "malformed config accepted"

    missing = _run(script, [*ok, "--config", str(tmp_path / "nope.json")])
    assert missing.returncode != 0, "missing config accepted"

    unknown = _run(script, [*ok, "--definitely-not-a-flag"])
    assert unknown.returncode == 2, "unknown flag should be an argparse error"
