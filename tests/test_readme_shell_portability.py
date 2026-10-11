"""Documented shell commands must work on GNU coreutils (BUG-AV).

`tail -50 jobs/*/job.log` fails with 'option used in invalid context -- 5'
when several files match; the portable multi-file form is `tail -n 50 ...`.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_uses_portable_tail_syntax():
    readme = (ROOT / "README.md").read_text()
    bad = re.findall(r"tail\s+-\d+", readme)
    assert not bad, f"non-portable tail usage: {bad}"


def test_documented_tail_command_succeeds_with_multiple_files(tmp_path):
    (tmp_path / "a.log").write_text("a\n")
    (tmp_path / "b.log").write_text("b\n")
    proc = subprocess.run(
        ["bash", "-lc", "tail -n 50 *.log"], cwd=str(tmp_path),
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_documented_job_log_command_runs_in_the_repo():
    logs = sorted((ROOT / "jobs").glob("*/job.log"))
    if len(logs) < 2:
        return  # nothing to glob; the syntax check above still applies
    proc = subprocess.run(
        ["bash", "-lc", "tail -n 50 jobs/*/job.log"], cwd=str(ROOT),
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr[-400:]
