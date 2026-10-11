"""submit_* tools must only send CLI flags their target scripts accept (BUG-Q).

submit_codon_optimization sent --organisms (unsupported) alongside
--compare-organisms; submit_comprehensive_analysis sent --lambda-range,
--organisms and --comprehensive to batch_processing.py, which accepted none
of them. Both jobs always failed with argparse exit 2.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

import server

ROOT = Path(__file__).resolve().parent.parent
TERMINAL = {"completed", "failed", "cancelled"}


def _drain(job_id, timeout=300.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        info = server.get_job_status(job_id)
        if info.get("status") in TERMINAL:
            return info
        time.sleep(0.2)
    raise AssertionError(f"job {job_id} did not finish")


def test_submit_codon_optimization_honours_the_organism_list(tmp_path):
    submitted = server.submit_codon_optimization(
        input_data="MNDTEAI", organisms=["human", "yeast"], output_dir=str(tmp_path)
    )
    info = _drain(submitted["job_id"])
    assert info["status"] == "completed", (info, server.get_job_log(submitted["job_id"]))
    result = server.get_job_result(submitted["job_id"])
    assert result["status"] == "success", result
    text = json.dumps(result["results"])
    assert "human" in text and "yeast" in text


def test_submit_comprehensive_analysis_sweeps_the_lambda_range(tmp_path):
    submitted = server.submit_comprehensive_analysis(
        input_data="examples/data/small_proteins.fasta",
        lambda_range=[0.0, 1.0, 1.0],
        output_dir=str(tmp_path),
    )
    info = _drain(submitted["job_id"])
    assert info["status"] == "completed", (info, server.get_job_log(submitted["job_id"]))

    payloads = list(tmp_path.glob("*.json"))
    assert payloads, "comprehensive run produced no JSON"
    data = json.loads(payloads[0].read_text())
    lambdas = sorted({round(float(r["lambda"]), 3) for r in data["results"]})
    assert lambdas == [0.0, 1.0], lambdas


def test_batch_cli_accepts_comprehensive_lambda_range(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/batch_processing.py"),
         "--input", str(ROOT / "examples/data/small_proteins.fasta"),
         "--comprehensive", "--lambda-range", "0", "1", "1",
         "--format", "all", "--output-dir", str(tmp_path)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stderr[-800:]
    assert (tmp_path / "batch_results.json").is_file()


def test_submit_tools_only_emit_flags_their_script_accepts(monkeypatch, tmp_path):
    """Generic guard: every submit_* command must be argparse-valid for its script."""
    from jobs.manager import JobManager

    captured = []

    def fake_submit_job(script_path, args, job_name=None):
        captured.append((Path(script_path).name, script_path, args))
        return {"status": "submitted", "job_id": "captured"}

    monkeypatch.setattr(server.job_manager, "submit_job", fake_submit_job)
    server.submit_lambda_optimization(input_data="x.fasta", lambda_range=[0, 1, 1])
    server.submit_codon_optimization(input_data="x.fasta", organisms=["human", "yeast"])
    server.submit_batch_processing(input_data="x.fasta")
    server.submit_comprehensive_analysis(input_data="x.fasta", lambda_range=[0, 1, 1])

    assert len(captured) == 4
    for script_name, script_path, args in captured:
        accepted = subprocess.run(
            [sys.executable, str(ROOT / script_path), "--help"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=60,
        ).stdout
        accepted_flags = set(__import__("re").findall(r"--[a-z][a-z0-9-]*", accepted))
        emitted = {tok for tok in JobManager(jobs_dir=tmp_path)._build_command(script_path, args, tmp_path) if tok.startswith("--")}
        unknown = emitted - accepted_flags
        assert not unknown, f"{script_name}: emits unsupported {sorted(unknown)}"
