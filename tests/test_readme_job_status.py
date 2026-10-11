"""get_job_status's documented shape must match the implementation (BUG-AC).

Workflow Example 4 showed {"status":"running","progress":45} and Features
promised "progress tracking", but get_job_status returns
status/job_id/job_name/submitted_at/started_at/completed_at -- no progress
percentage is produced by the scripts.
"""
import re
import time
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
TERMINAL = {"completed", "failed", "cancelled"}


def _documented_job_status_fields():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("### 4. Large-Scale Analysis (Background)", 1)[1]
    block = re.search(r"Use get_job_status[^\n]*\n→ Returns: (\{.*?\})", section, re.S)
    assert block, "no documented get_job_status return under Workflow Example 4"
    return set(re.findall(r'"([a-z_]+)"\s*:', block.group(1)))


def _live_status_fields(tmp_path):
    submitted = server.submit_batch_processing(
        input_data="examples/data/small_proteins.fasta",
        output_format="json",
        output_dir=str(tmp_path),
    )
    job_id = submitted["job_id"]
    for _ in range(300):
        info = server.get_job_status(job_id)
        if info.get("status") in TERMINAL:
            return info
        time.sleep(0.2)
    raise AssertionError("job did not finish")


def test_documented_get_job_status_fields_exist(tmp_path):
    documented = _documented_job_status_fields()
    actual = set(_live_status_fields(tmp_path))
    missing = documented - actual
    assert not missing, f"documented but never returned: {sorted(missing)}"


def test_documented_progress_matches_the_implementation(tmp_path):
    """The manager returns progress 0.0 while running and 100.0 on completion."""
    info = _live_status_fields(tmp_path)
    assert info["progress"] == 100.0
    assert "progress" in _documented_job_status_fields()
