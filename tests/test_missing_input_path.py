"""A missing input path must fail with a clear file-not-found error (BUG-CX).

input_data is documented as "a protein sequence string or a path to a file",
but a mistyped path fell through to the "treat it as a sequence" branch, so
the caller saw "Invalid protein sequence" (single) or "LinearDesign produced
no mRNA sequence" (lambda / codon) instead of "file not found". A bare
sequence cannot contain '/', '\\' or a dotted suffix, so a missing input with
those is a path.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402

MISSING = "/nonexistent/definitely_missing.fasta"


def test_single_script_raises_file_not_found():
    import single_optimization

    with pytest.raises(FileNotFoundError):
        single_optimization.run_single_optimization(MISSING)


def test_lambda_script_raises_file_not_found():
    import lambda_optimization

    with pytest.raises(FileNotFoundError):
        lambda_optimization.run_lambda_optimization(MISSING, lambda_value=1.0)


def test_codon_script_raises_file_not_found():
    import codon_usage_optimization

    with pytest.raises(FileNotFoundError):
        codon_usage_optimization.run_codon_usage_optimization(MISSING, organism="yeast")


def test_tools_surface_a_file_not_found_error():
    for label, result in {
        "single": server.optimize_single_sequence(input_data=MISSING),
        "lambda": server.optimize_lambda_tuning(input_data=MISSING, lambda_value=1.0),
        "codon": server.optimize_codon_usage(input_data=MISSING, organism="yeast"),
    }.items():
        assert result["status"] == "error", (label, result)
        assert "not found" in result["error"].lower(), (label, result)


def test_a_bare_sequence_is_still_a_sequence():
    result = server.optimize_single_sequence(input_data="MNDTEAI")
    assert result["status"] == "success"
