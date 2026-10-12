"""Contract tests for the reconstructed async job manager (BUG-A)."""
import time
from pathlib import Path

import pytest

from jobs.manager import JobManager, JobMetadata, JobStatus

FIXTURES = __import__("pathlib").Path(__file__).resolve().parent / "_scripts"
TERMINAL = {"completed", "failed", "cancelled"}


def wait_for(manager, job_id, timeout=20.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        info = manager.get_job_status(job_id)
        if info.get("status") in TERMINAL:
            return info
        time.sleep(0.1)
    raise AssertionError(f"job {job_id} did not reach a terminal state in {timeout}s")


def test_submit_returns_job_id_and_persists_metadata(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    result = manager.submit_job(str(FIXTURES / "ok_job.py"), {"input": "MNDTEAI"}, "ok")

    assert result["status"] == "submitted"
    job_id = result["job_id"]
    assert job_id
    assert (tmp_path / job_id / "metadata.json").exists()
    wait_for(manager, job_id)


def test_successful_job_completes_with_result_and_log(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    job_id = manager.submit_job(str(FIXTURES / "ok_job.py"), {"input": "MNDTEAI"}, "ok")["job_id"]

    info = wait_for(manager, job_id)
    assert info["status"] == JobStatus.COMPLETED.value

    result = manager.get_job_result(job_id)
    assert result["status"] == "success"
    assert result["results"]["result.json"]["success"] is True
    assert "MNDTEAI" in result["results"]["result.json"]["argv"]

    log = manager.get_job_log(job_id)
    assert log["status"] == "success"
    assert any("OK_JOB_DONE" in line for line in log["log_lines"])

    listing = manager.list_jobs()
    assert listing["status"] == "success"
    assert [j["job_id"] for j in listing["jobs"]] == [job_id]


def test_failed_job_records_error(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    job_id = manager.submit_job(str(FIXTURES / "fail_job.py"), {}, "boom")["job_id"]

    info = wait_for(manager, job_id)
    assert info["status"] == JobStatus.FAILED.value
    assert info["error"]


def test_cancel_marks_job_cancelled_and_is_terminal(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    job_id = manager.submit_job(str(FIXTURES / "slow_job.py"), {}, "slow")["job_id"]

    # Wait until the process is actually running before cancelling.
    deadline = time.time() + 10
    while time.time() < deadline and manager.get_job_status(job_id)["status"] != JobStatus.RUNNING.value:
        time.sleep(0.1)
    assert manager.cancel_job(job_id)["status"] == "success"

    info = wait_for(manager, job_id)
    assert info["status"] == JobStatus.CANCELLED.value
    # Sticky: a later poll must not flip back to failed.
    time.sleep(0.5)
    assert manager.get_job_status(job_id)["status"] == JobStatus.CANCELLED.value


def test_unknown_job_is_reported_as_error(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    assert manager.get_job_status("nope")["status"] == "error"
    assert manager.get_job_result("nope")["status"] == "error"
    assert manager.get_job_log("nope")["status"] == "error"
    assert manager.cancel_job("nope")["status"] == "error"


def test_build_command_translates_mcp_args_to_cli_flags(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    cmd = manager._build_command(
        "scripts/lambda_optimization.py",
        {"sequences": "MNDTEAI", "lambda_range": "0,5,1", "output_dir": "/tmp/out", "verbose": True},
        tmp_path / "job",
    )
    assert cmd[1].endswith("lambda_optimization.py")
    assert "--sequences" in cmd and "MNDTEAI" in cmd
    assert cmd[cmd.index("--lambda-range"):cmd.index("--lambda-range") + 4] == ["--lambda-range", "0", "5", "1"]
    assert cmd[cmd.index("--output-dir") + 1] == "/tmp/out"
    assert "--verbose" in cmd


def test_build_command_handles_boolean_flags_without_values(tmp_path):
    manager = JobManager(jobs_dir=tmp_path)
    cmd = manager._build_command(
        "scripts/codon_usage_optimization.py",
        {"input": "x.fasta", "compare_organisms": True, "organisms": "human,yeast"},
        tmp_path / "job",
    )
    assert "--compare-organisms" in cmd
    assert "--organisms" in cmd and "human,yeast" in cmd


def test_result_is_found_when_the_caller_supplies_output_dir(tmp_path):
    """BUG-K: artifacts written outside the job dir must still be retrievable."""
    out_dir = tmp_path / "caller_out"
    manager = JobManager(jobs_dir=tmp_path / "jobs")
    job_id = manager.submit_job(
        str(FIXTURES / "ok_job.py"), {"output_dir": str(out_dir)}, "external-out"
    )["job_id"]

    wait_for(manager, job_id)
    result = manager.get_job_result(job_id)
    assert result["status"] == "success"
    assert result["results"]["result.json"]["success"] is True


def test_metadata_writes_are_atomic_under_concurrent_reads(tmp_path):
    """BUG-R: readers must never observe a half-written metadata.json."""
    import threading

    manager = JobManager(jobs_dir=tmp_path)
    job_id = "race"
    (tmp_path / job_id).mkdir()

    def meta():
        return JobMetadata(job_id=job_id, job_name="race", script_path="x.py",
                           args={}, status=JobStatus.COMPLETED, submitted_at="now")

    manager._save_metadata(job_id, meta())  # seed one valid file first
    stop = threading.Event()
    failures = []

    def writer():
        while not stop.is_set():
            manager._save_metadata(job_id, meta())

    thread = threading.Thread(target=writer, daemon=True)
    thread.start()
    try:
        for _ in range(3000):
            loaded = manager._load_metadata(job_id)
            if loaded is None or getattr(loaded, "job_id", None) != job_id:
                failures.append(loaded)
                break
    finally:
        stop.set()
        thread.join(timeout=5)

    assert not failures, f"observed a torn metadata read: {failures[:1]}"


def test_max_concurrent_jobs_is_enforced(tmp_path):
    """BUG-CC: max_concurrent_jobs was stored but never used, so every
    submitted job started immediately."""
    manager = JobManager(jobs_dir=tmp_path, max_concurrent_jobs=1)
    ids = [manager.submit_job(str(FIXTURES / "slow_job.py"), {}, f"s{i}")["job_id"]
           for i in range(3)]
    try:
        deadline = time.time() + 15
        while time.time() < deadline:
            states = [manager.get_job_status(i)["status"] for i in ids]
            if states.count("running") == 1 and states.count("pending") == 2:
                break
            time.sleep(0.2)
        states = [manager.get_job_status(i)["status"] for i in ids]
        assert states.count("running") == 1, states
        assert states.count("pending") == 2, states
    finally:
        for job_id in ids:
            manager.cancel_job(job_id)


def test_cleanup_old_jobs_is_dry_run_by_default(tmp_path):
    """R13/BUG-CD: destructive cleanup must be opt-in, not the default."""
    from datetime import datetime, timedelta

    manager = JobManager(jobs_dir=tmp_path)
    old_id, fresh_id = "oldjob", "freshjob"
    old_time = (datetime.now() - timedelta(days=90)).isoformat()
    for job_id, completed in ((old_id, old_time), (fresh_id, datetime.now().isoformat())):
        (tmp_path / job_id).mkdir()
        manager._save_metadata(job_id, JobMetadata(
            job_id=job_id, job_name=job_id, script_path="x.py", args={},
            status=JobStatus.COMPLETED, submitted_at=old_time, completed_at=completed))

    dry = manager.cleanup_old_jobs(days=30)
    assert dry["status"] == "success"
    assert old_id in dry["candidates"]
    assert fresh_id not in dry["candidates"]
    assert (tmp_path / old_id).exists(), "dry run must not delete anything"

    applied = manager.cleanup_old_jobs(days=30, delete=True)
    assert applied["status"] == "success"
    assert applied["deleted_jobs"] == [old_id]
    assert not (tmp_path / old_id).exists()
    assert (tmp_path / fresh_id).exists()


def test_load_job_results_discovers_script_artifacts(tmp_path):
    """BUG-CF: it looked for hard-coded output.json/results.json/output.txt
    and always found nothing, so "validate job results" validated nothing."""
    manager = JobManager(jobs_dir=tmp_path)
    job_id = manager.submit_job(str(FIXTURES / "ok_job.py"), {}, "ok")["job_id"]
    wait_for(manager, job_id)

    artifacts = manager._load_job_results(job_id, tmp_path / job_id)
    names = sorted(Path(a).name for a in artifacts)
    assert "result.json" in names, names

    # A caller-supplied output_dir is mirrored there (BUG-K), while the job's
    # own directory stays authoritative so a later reuse of that directory
    # cannot corrupt this job's result (BUG-DF).
    out_dir = tmp_path / "caller"
    job_id2 = manager.submit_job(str(FIXTURES / "ok_job.py"),
                                 {"output_dir": str(out_dir)}, "ok2")["job_id"]
    wait_for(manager, job_id2)
    artifacts2 = manager._load_job_results(job_id2, tmp_path / job_id2)
    assert artifacts2, artifacts2
    assert all(Path(a).parent == tmp_path / job_id2 for a in artifacts2), artifacts2
    assert (out_dir / "result.json").is_file()


def test_empty_string_args_are_not_forwarded(tmp_path):
    """BUG-CO: an empty value was passed as `--flag ''`, which bypassed the
    manager's default output dir -- the job then 'completed' with no artifact
    and get_job_result failed."""
    manager = JobManager(jobs_dir=tmp_path)
    cmd = manager._build_command("scripts/batch_processing.py",
                                 {"input": "x", "output_dir": "", "format": "  "},
                                 tmp_path / "job")
    assert "" not in cmd and "  " not in cmd, cmd
    assert "--output-dir" in cmd and str(tmp_path / "job") in cmd


def test_tool_with_empty_output_dir_still_yields_a_result(tmp_path):
    from jobs.manager import job_manager  # noqa: PLC0415 - module singleton
    submitted = job_manager.submit_job(
        str(FIXTURES / "ok_job.py"), {"output_dir": ""}, "empty-out")
    wait_for(job_manager, submitted["job_id"])
    assert job_manager.get_job_result(submitted["job_id"])["status"] == "success"


def test_job_cwd_is_absolute_even_with_a_relative_script_path(tmp_path):
    """BUG-CQ: the cwd came from script_path.parent.parent without resolving,
    so a relative script path produced a cwd that depended on the process cwd
    (for real scripts that is the project root, but '.' when the server runs
    elsewhere)."""
    manager = JobManager(jobs_dir=tmp_path)
    script = "tests/_scripts/cwd_job.py"
    job_id = manager.submit_job(script, {}, "cwd")["job_id"]
    wait_for(manager, job_id)
    result = manager.get_job_result(job_id)
    assert result["status"] == "success", result
    reported = Path(result["results"]["result.json"]["cwd"])
    assert reported.is_absolute(), reported
    assert reported == Path(script).resolve().parent.parent, reported


def test_a_second_active_job_cannot_share_an_output_dir(tmp_path):
    """BUG-DF: two live jobs writing batch_results.json into one dir clobbered
    each other -- get_job_result(A) then returned B's records. Refuse the
    second claim so the corruption cannot happen silently."""
    manager = JobManager(jobs_dir=tmp_path / "jobs")
    shared = tmp_path / "shared"
    first = manager.submit_job(str(FIXTURES / "slow_job.py"), {"output_dir": str(shared)}, "a")
    assert first["status"] == "submitted"
    second = manager.submit_job(str(FIXTURES / "slow_job.py"), {"output_dir": str(shared)}, "b")
    assert second["status"] == "error", second
    assert "unique" in second["error"], second
    manager.cancel_job(first["job_id"])


def test_output_dir_is_released_once_the_job_finishes(tmp_path):
    manager = JobManager(jobs_dir=tmp_path / "jobs")
    shared = tmp_path / "shared"
    first = manager.submit_job(str(FIXTURES / "ok_job.py"), {"output_dir": str(shared)}, "a")
    wait_for(manager, first["job_id"])
    again = manager.submit_job(str(FIXTURES / "ok_job.py"), {"output_dir": str(shared)}, "b")
    assert again["status"] == "submitted", again


def test_sequential_reuse_of_one_output_dir_keeps_each_result_correct(tmp_path):
    """BUG-DF: a later job reusing the caller's output_dir used to overwrite an
    earlier job's artifact, so get_job_result(earlier) returned the later job's
    data. Each job keeps its own authoritative copy (mirrored to the caller)."""
    manager = JobManager(jobs_dir=tmp_path / "jobs")
    shared = tmp_path / "shared"
    first = manager.submit_job(
        str(FIXTURES / "ok_job.py"), {"input": "AAA", "output_dir": str(shared)}, "a"
    )["job_id"]
    wait_for(manager, first)
    second = manager.submit_job(
        str(FIXTURES / "ok_job.py"), {"input": "BBB", "output_dir": str(shared)}, "b"
    )["job_id"]
    wait_for(manager, second)

    ra = manager.get_job_result(first)
    rb = manager.get_job_result(second)
    assert "AAA" in ra["results"]["result.json"]["argv"], ra
    assert "BBB" in rb["results"]["result.json"]["argv"], rb
    # the caller's directory reflects the most recent job (mirror)
    assert "BBB" in (shared / "result.json").read_text()


def test_mirror_failure_does_not_fail_the_job(tmp_path):
    """BUG-DG: the mirror is a courtesy copy -- if the caller's output_dir
    cannot be written, the job must stay completed (its own artifact exists),
    with a warning instead of a bogus "Execution error"."""
    manager = JobManager(jobs_dir=tmp_path / "jobs")
    blocker = tmp_path / "file"; blocker.write_text("x")          # a FILE ...
    bad_dir = blocker / "cannot"                                  # ... so this cannot be a dir
    job_id = manager.submit_job(
        str(FIXTURES / "ok_job.py"), {"output_dir": str(bad_dir)}, "mirror-fail"
    )["job_id"]

    info = wait_for(manager, job_id)
    assert info["status"] == "completed", info
    assert info.get("warning") and "mirror" in info["warning"], info

    result = manager.get_job_result(job_id)
    assert result["status"] == "success", result
    assert result["results"]["result.json"]["success"] is True
    assert (tmp_path / "jobs" / job_id / "result.json").is_file()


@pytest.mark.parametrize("bad_id", [None, 123, ["x"]])
def test_job_id_tools_return_errors_instead_of_raising(tmp_path, bad_id):
    """BUG-DH: _load_metadata built the path outside its try, so a non-string
    job_id raised TypeError instead of the documented error dict."""
    manager = JobManager(jobs_dir=tmp_path / "jobs")
    for fn in (manager.get_job_status, manager.get_job_result, manager.cancel_job):
        result = fn(bad_id)
        assert result["status"] == "error", (fn.__name__, result)
    log = manager.get_job_log(bad_id)
    assert log["status"] == "error", log


@pytest.mark.parametrize("bad_tail", ["5", None, 3.5, [2]])
def test_get_job_log_tolerates_a_bad_tail(tmp_path, bad_tail):
    """The tail comparison sits inside the read guard, so a non-int tail must
    return the documented error payload rather than raising (BUG-DH sibling)."""
    manager = JobManager(jobs_dir=tmp_path)
    job_id = manager.submit_job(str(FIXTURES / "ok_job.py"), {}, "ok")["job_id"]
    wait_for(manager, job_id)
    result = manager.get_job_log(job_id, tail=bad_tail)
    assert result["status"] == "error", result
