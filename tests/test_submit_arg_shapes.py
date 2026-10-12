"""The submit_* tools must validate their argument shapes (BUG-DI).

BUG-CV fixed lambda_range for submit_lambda_optimization but not for
submit_comprehensive_analysis, whose non-3 range reaches the CLI's
argparse(nargs=3) and dies with "unrecognized arguments: 3". Malformed
organisms/lambda_range also raised TypeError (None/int) or produced a garbage
command (a bare string is joined character by character).
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


@pytest.mark.parametrize("call", [
    lambda: server.submit_lambda_optimization(input_data="MNDTEAI", lambda_range=123),
    lambda: server.submit_lambda_optimization(input_data="MNDTEAI", lambda_range="0,5,1"),
    lambda: server.submit_lambda_optimization(input_data="MNDTEAI", lambda_range=[0, 1, 2, 3]),
    lambda: server.submit_codon_optimization(input_data="MNDTEAI", organisms=None),
    lambda: server.submit_codon_optimization(input_data="MNDTEAI", organisms="human"),
    lambda: server.submit_comprehensive_analysis(
        input_data="examples/data/small_proteins.fasta", lambda_range=[0, 1, 2, 3]),
    lambda: server.submit_comprehensive_analysis(
        input_data="examples/data/small_proteins.fasta", lambda_range=None),
])
def test_bad_shapes_return_a_structured_error(call):
    result = call()
    assert result["status"] == "error", result
    assert "job_id" not in result


def test_valid_shapes_still_submit(tmp_path):
    submitted = server.submit_codon_optimization(
        input_data="MNDTEAI", organisms=["human", "yeast"], output_dir=str(tmp_path))
    assert submitted["status"] == "submitted", submitted
    server.cancel_job(submitted["job_id"])
