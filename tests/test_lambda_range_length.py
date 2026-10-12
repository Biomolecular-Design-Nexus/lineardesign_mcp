"""lambda_range is [start, stop, step]; arbitrary lists are rejected (BUG-CV).

submit_lambda_optimization's docstring advertised "or explicit list" (step6
repeated "or list"), but the CLI is argparse nargs=3 and the script unpacks
exactly three values: [0,1,2,3] submitted a job that died with rc=2
("unrecognized arguments: 3"), and a three-element "explicit list" was
silently re-read as start/stop/step. A non-3 list must fail fast, clearly.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def test_sync_rejects_a_non_three_lambda_range():
    result = server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_range=[0, 1, 2, 3])
    assert result["status"] == "error"
    assert "start, stop, step" in result["error"]


def test_submit_rejects_a_non_three_lambda_range():
    result = server.submit_lambda_optimization(input_data="MNDTEAI", lambda_range=[1])
    assert result["status"] == "error"
    assert "start, stop, step" in result["error"]
    assert "job_id" not in result  # must not submit a doomed job


def test_three_element_range_still_sweeps():
    result = server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_range=[0, 2, 1])
    assert result["status"] == "success"
    assert result["lambda_values"] == [0.0, 1.0, 2.0]


def test_docs_do_not_advertise_an_arbitrary_lambda_list():
    for doc in ("reports/step6_mcp_tools.md", "src/server.py"):
        text = (ROOT / doc).read_text()
        assert "or explicit list" not in text, doc
        assert "[start,stop,step] or list" not in text, doc
