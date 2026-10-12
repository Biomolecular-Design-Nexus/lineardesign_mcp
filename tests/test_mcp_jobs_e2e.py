"""End-to-end async job test through src/server.py's submit tool (R11).

Checks transport (server import + tool call), payload business status,
job terminal status and artifact existence/format.
"""
import json
import time

import pytest

import server

TERMINAL = {"completed", "failed", "cancelled"}


def _drain(job_id, timeout=120.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        info = server.get_job_status(job_id)
        if info.get("status") in TERMINAL:
            return info
        time.sleep(0.2)
    raise AssertionError(f"job {job_id} did not finish in {timeout}s")


def test_submit_batch_processing_completes_with_a_real_artifact(tmp_path):
    submitted = server.submit_batch_processing(
        input_data="examples/data/small_proteins.fasta",
        lambda_value=1.0,
        output_format="json",
        output_dir=str(tmp_path),
        job_name="e2e_batch",
    )
    assert submitted["status"] == "submitted"
    job_id = submitted["job_id"]

    info = _drain(job_id)
    assert info["status"] == "completed", info

    result = server.get_job_result(job_id)
    assert result["status"] == "success", result

    artifacts = list(tmp_path.glob("*.json"))
    assert artifacts, "no JSON artifact produced"
    payload = json.loads(artifacts[0].read_text())
    assert payload["results"], "empty results payload"


def test_failed_job_reports_failed_and_keeps_the_log(tmp_path):
    submitted = server.submit_batch_processing(
        input_data="examples/data/does_not_exist.fasta",
        output_format="json",
        output_dir=str(tmp_path),
        job_name="e2e_bad",
    )
    info = _drain(submitted["job_id"])
    assert info["status"] == "failed"
    assert info.get("error")
    log = server.get_job_log(submitted["job_id"])
    assert log["status"] == "success" and log["log_lines"]


ASYNC_CASES = [
    (
        "submit_lambda_optimization",
        lambda d: server.submit_lambda_optimization(
            input_data="MNDTEAI", lambda_range=[0, 2, 1], output_dir=d
        ),
        "lambda_optimization_results.csv",
    ),
    (
        "submit_codon_optimization",
        lambda d: server.submit_codon_optimization(
            input_data="MNDTEAI", organisms=["human", "yeast"], output_dir=d
        ),
        "codon_usage_optimization_results.txt",
    ),
    (
        "submit_comprehensive_analysis",
        lambda d: server.submit_comprehensive_analysis(
            input_data="examples/data/small_proteins.fasta", lambda_range=[0, 2, 1], output_dir=d
        ),
        "batch_results.csv",
    ),
]


@pytest.mark.parametrize("name,submit,artifact", ASYNC_CASES, ids=[c[0] for c in ASYNC_CASES])
def test_every_async_tool_completes_with_an_artifact(tmp_path, name, submit, artifact):
    """R11: each submit_* tool must reach `completed` and leave a real file."""
    submitted = submit(str(tmp_path))
    assert submitted["status"] == "submitted", submitted

    info = _drain(submitted["job_id"])
    assert info["status"] == "completed", info

    result = server.get_job_result(submitted["job_id"])
    assert result["status"] == "success", result
    assert (tmp_path / artifact).is_file(), sorted(p.name for p in tmp_path.glob("*"))
