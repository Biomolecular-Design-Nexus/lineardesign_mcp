#!/usr/bin/env python3
"""
Job management for long-running LinearDesign tasks.

This module provides asynchronous job execution and tracking for batch operations
and multi-parameter optimization tasks that may take longer to complete.
"""

import uuid
import json
import shutil
import subprocess
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from dataclasses import dataclass
import time
import sys
import os

class JobStatus(Enum):
    """Job execution status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class JobMetadata:
    """Job metadata structure."""
    job_id: str
    job_name: str
    script_path: str
    args: Dict[str, Any]
    status: JobStatus
    submitted_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    progress: float = 0.0
    warning: Optional[str] = None


class JobManager:
    """Manages asynchronous job execution for LinearDesign operations."""

    def __init__(self, jobs_dir: Optional[Path] = None, max_concurrent_jobs: int = 4):
        """Initialize job manager.

        Args:
            jobs_dir: Directory to store job data
            max_concurrent_jobs: Maximum number of concurrent jobs
        """
        self.jobs_dir = jobs_dir or Path(__file__).parent.parent.parent / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.max_concurrent_jobs = max_concurrent_jobs
        # Limits how many jobs actually run at once; extra submissions stay
        # PENDING until a slot frees (BUG-CC: the parameter used to be unused).
        self._slots = threading.Semaphore(max(1, int(max_concurrent_jobs)))
        self._running_jobs: Dict[str, subprocess.Popen] = {}
        self._job_threads: Dict[str, threading.Thread] = {}
        # job_id -> resolved caller-supplied output_dir, held while the job is
        # alive: two live jobs writing the same fixed filenames would clobber
        # each other's artifacts (BUG-DF).
        self._output_claims: Dict[str, str] = {}
        self._lock = threading.Lock()

    def submit_job(
        self,
        script_path: str,
        args: Dict[str, Any],
        job_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Submit a new job for background execution.

        Args:
            script_path: Path to the script to run
            args: Arguments to pass to the script
            job_name: Optional name for the job

        Returns:
            Dict with job_id and submission status
        """
        # Generate unique job ID
        job_id = str(uuid.uuid4())[:8]

        # Reserve a caller-supplied output_dir for this job's lifetime. The
        # scripts write fixed file names into it, so two live jobs sharing one
        # would overwrite each other and get_job_result() would hand back the
        # wrong job's data (BUG-DF).
        supplied = args.get("output_dir")
        if supplied is not None and str(supplied).strip():
            resolved = str(Path(str(supplied)).resolve())
            with self._lock:
                owner = next((jid for jid, d in self._output_claims.items() if d == resolved), None)
                if owner is not None:
                    return {
                        "status": "error",
                        "error": (f"output_dir {supplied!r} is already in use by job "
                                  f"{owner}; use a unique directory per job"),
                    }
                self._output_claims[job_id] = resolved
            # The scripts write fixed file names, so run them in the job's own
            # directory and mirror the results into the caller's directory
            # afterwards. A later job reusing that directory then cannot make
            # this job's get_job_result() report the wrong data (BUG-DF).
            args = dict(args)
            args["_mirror_output_dir"] = str(supplied)
            del args["output_dir"]

        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # Create job metadata
        metadata = JobMetadata(
            job_id=job_id,
            job_name=job_name or f"lineardesign_{job_id}",
            script_path=script_path,
            args=args.copy(),
            status=JobStatus.PENDING,
            submitted_at=datetime.now().isoformat()
        )

        # Save metadata
        self._save_metadata(job_id, metadata)

        # Start job execution
        self._start_job_thread(job_id)

        return {
            "status": "submitted",
            "job_id": job_id,
            "job_name": metadata.job_name,
            "message": f"Job {job_id} submitted. Use get_job_status('{job_id}') to monitor progress."
        }

    def _start_job_thread(self, job_id: str):
        """Start job execution in a background thread."""
        def run_job():
            try:
                self._execute_job(job_id)
            except Exception as e:
                # Handle any thread-level exceptions
                metadata = self._load_metadata(job_id)
                if metadata:
                    metadata.status = JobStatus.FAILED
                    metadata.error = f"Thread execution error: {str(e)}"
                    metadata.completed_at = datetime.now().isoformat()
                    self._save_metadata(job_id, metadata)
            finally:
                # Clean up thread tracking and release the output_dir claim
                with self._lock:
                    self._running_jobs.pop(job_id, None)
                    self._job_threads.pop(job_id, None)
                    self._output_claims.pop(job_id, None)

        # Create and start thread
        thread = threading.Thread(target=run_job, daemon=True)
        self._job_threads[job_id] = thread
        thread.start()

    def _execute_job(self, job_id: str):
        """Execute a job in the background, respecting max_concurrent_jobs."""
        with self._slots:
            metadata = self._load_metadata(job_id)
            if not metadata:
                return
            # A job cancelled while it was still PENDING must not start.
            if metadata.status == JobStatus.CANCELLED:
                return
            self._execute_job_locked(job_id, metadata)

    def _execute_job_locked(self, job_id: str, metadata: JobMetadata):
        job_dir = self.jobs_dir / job_id
        log_file = job_dir / "job.log"

        metadata.status = JobStatus.RUNNING
        metadata.started_at = datetime.now().isoformat()
        self._save_metadata(job_id, metadata)

        try:
            # Build command
            cmd = self._build_command(metadata.script_path, metadata.args, job_dir)

            # Use project root as working directory (resolve first: a relative
            # script path would otherwise make the scripts' `repo/...` lookups
            # depend on the server's cwd) -- BUG-CQ.
            project_root = Path(metadata.script_path).resolve().parent.parent

            # Execute script
            with open(log_file, 'w') as log:
                log.write(f"Job {job_id} started at {metadata.started_at}\\n")
                log.write(f"Command: {' '.join(cmd)}\\n")
                log.write(f"Working directory: {project_root}\\n")
                log.write("=" * 50 + "\\n")
                log.flush()

                # Start process
                process = subprocess.Popen(
                    cmd,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    cwd=str(project_root),
                    text=True,
                    env=self._get_environment()
                )

                # Track running process
                with self._lock:
                    self._running_jobs[job_id] = process

                # Wait for completion
                return_code = process.wait()

                # Log completion
                log.write("\\n" + "=" * 50 + "\\n")
                log.write(f"Job completed with return code: {return_code}\\n")
                log.write(f"Completed at: {datetime.now().isoformat()}\\n")

            # Update metadata based on result
            if return_code == 0:
                metadata.status = JobStatus.COMPLETED
                metadata.progress = 100.0

                # The job wrote into its own directory; copy the artifacts to
                # the caller's output_dir (if they gave one) so they still find
                # the files where they asked. Best effort: a mirror failure is
                # a warning, never a job failure (BUG-DG).
                metadata.warning = self._mirror_artifacts(job_id, metadata)
                if metadata.warning:
                    with open(log_file, "a") as log:
                        log.write(f"WARNING: {metadata.warning}\n")
            else:
                metadata.status = JobStatus.FAILED
                metadata.error = f"Process exited with code {return_code}"

        except subprocess.TimeoutExpired:
            metadata.status = JobStatus.FAILED
            metadata.error = "Job timed out"

        except Exception as e:
            metadata.status = JobStatus.FAILED
            metadata.error = f"Execution error: {str(e)}"

        finally:
            latest = self._load_metadata(job_id)
            if latest and latest.status == JobStatus.CANCELLED:
                metadata.status = JobStatus.CANCELLED
                metadata.error = None
            metadata.completed_at = datetime.now().isoformat()
            self._save_metadata(job_id, metadata)

    def _build_command(self, script_path: str, args: Dict[str, Any], job_dir: Path) -> List[str]:
        """Build command line for script execution."""
        # Use the interpreter running the server: a bare "python" may not be on
        # PATH for the MCP host, and would bypass the project environment.
        # Resolve the script too: the job runs from the project root, so a
        # relative path (as submitted) would not resolve there -- BUG-CQ.
        cmd = [sys.executable, str(Path(script_path).resolve())]

        # Add script arguments. None and blank strings mean "not supplied":
        # forwarding `--flag ''` would add an empty argument and bypass
        # defaults such as the job output dir, leaving a "completed" job with
        # no artifact (BUG-CO).
        for key, value in args.items():
            if value is not None and not (isinstance(value, str) and not value.strip()):
                if key.startswith("_"):  # Skip internal parameters
                    continue

                # lambda_range is argparse(nargs=3): expand "0,5,1" (or a
                # list) into three separate argv entries.
                if key == "lambda_range":
                    parts = value.split(",") if isinstance(value, str) else [str(v) for v in value]
                    cmd.extend(["--lambda-range", *[str(p).strip() for p in parts]])
                    continue

                # Convert parameter name to CLI format
                cli_param = f"--{key.replace('_', '-')}"
                cmd.append(cli_param)

                # Handle different value types
                if isinstance(value, bool):
                    if not value:  # Only add flag if True
                        cmd.pop()  # Remove the flag
                elif isinstance(value, (list, tuple)):
                    cmd.append(",".join(map(str, value)))
                else:
                    cmd.append(str(value))

        # Add output directory if not specified. The scripts derive their own
        # filenames inside it (batch_results.json, *_results.txt, ...).
        if "--output" not in cmd and "--output-dir" not in cmd:
            cmd.extend(["--output-dir", str(job_dir)])

        return cmd

    def _get_environment(self) -> Dict[str, str]:
        """Get environment variables for script execution."""
        env = os.environ.copy()

        # Ensure Python path includes our scripts
        scripts_dir = str(Path(__file__).parent.parent.parent / "scripts")
        if "PYTHONPATH" in env:
            env["PYTHONPATH"] = f"{scripts_dir}:{env['PYTHONPATH']}"
        else:
            env["PYTHONPATH"] = scripts_dir

        return env

    def _result_dirs(self, job_id: str):
        """Directories a job's artifacts may live in (job dir + output_dir)."""
        dirs = [self.jobs_dir / job_id]
        metadata = self._load_metadata(job_id)
        supplied = (metadata.args or {}).get("_mirror_output_dir") if metadata else None
        if supplied:
            candidate = Path(supplied)
            if candidate.resolve() not in {d.resolve() for d in dirs}:
                dirs.append(candidate)
        return dirs

    def _artifact_files(self, job_id: str):
        """Every file a finished job produced, excluding metadata and the log.

        The job's own directory is authoritative; the caller-supplied
        ``output_dir`` is only a fallback for jobs submitted before the mirror
        existed (BUG-DF).
        """
        dirs = self._result_dirs(job_id)
        for directory in dirs:
            if directory.is_dir():
                artifacts = [p for p in sorted(directory.iterdir())
                             if p.is_file() and p.name not in ("metadata.json", "job.log")]
                if artifacts:
                    return artifacts
        return []

    def _mirror_artifacts(self, job_id: str, metadata: JobMetadata) -> Optional[str]:
        """Copy the job's own artifacts into the caller-supplied output_dir.

        Best effort: the job's artifacts already live in its own directory, so
        a mirror failure (unwritable target, ...) must not fail the job -- it
        is returned as a warning instead (BUG-DG).
        """
        target = (metadata.args or {}).get("_mirror_output_dir")
        if not target:
            return None
        try:
            out_dir = Path(str(target))
            out_dir.mkdir(parents=True, exist_ok=True)
            job_dir = self.jobs_dir / job_id
            for artifact in self._artifact_files(job_id):
                if artifact.parent == job_dir:
                    shutil.copy2(artifact, out_dir / artifact.name)
        except OSError as exc:
            return f"could not mirror artifacts to {target}: {exc}"
        return None

    def _load_job_results(self, job_id: str, job_dir: Path):
        """Discover this job's artifact files.

        Returns the artifacts (job dir plus any caller-supplied output_dir).
        get_job_result() surfaces them to callers; the completion check in
        _execute_job uses the same discovery so "done" and "has output" agree.
        """
        return self._artifact_files(job_id)

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a submitted job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        # Basic status information
        result = {
            "job_id": job_id,
            "job_name": metadata.job_name,
            "status": metadata.status.value,
            "progress": metadata.progress,
            "submitted_at": metadata.submitted_at,
            "started_at": metadata.started_at,
            "completed_at": metadata.completed_at
        }

        # Add error information if failed
        if metadata.status == JobStatus.FAILED:
            result["error"] = metadata.error

        # Non-fatal note (e.g. the caller's output_dir could not be mirrored)
        if metadata.warning:
            result["warning"] = metadata.warning

        # Add runtime information if available
        if metadata.started_at and metadata.status == JobStatus.RUNNING:
            started = datetime.fromisoformat(metadata.started_at)
            runtime = (datetime.now() - started).total_seconds()
            result["runtime_seconds"] = runtime

        return {"status": "success", **result}

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        """Get results of a completed job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if metadata.status != JobStatus.COMPLETED:
            return {
                "status": "error",
                "error": f"Job not completed. Current status: {metadata.status.value}",
                "job_status": metadata.status.value
            }

        # Look for result files in the job dir and, when the caller supplied
        # one, in their output directory. Filenames are script-defined
        # (batch_results.json, single_optimization_results.txt, ...), so scan
        # rather than hard-coding one output.json.
        results = {}
        for path in self._artifact_files(job_id):
            try:
                if path.suffix == ".json":
                    results[path.name] = json.loads(path.read_text())
                else:
                    results[path.name] = path.read_text()
            except Exception as e:
                results[f"{path.name}_error"] = f"Failed to read {path}: {e}"

        if results:
            payload = {
                "status": "success",
                "job_id": job_id,
                "job_name": metadata.job_name,
                "completed_at": metadata.completed_at,
                "results": results
            }
            if metadata.warning:
                payload["warning"] = metadata.warning
            return payload
        else:
            return {
                "status": "error",
                "error": "No result files found",
                "job_id": job_id
            }

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        """Get log output from a job."""
        try:
            log_file = self.jobs_dir / str(job_id) / "job.log"
            exists = log_file.exists()
        except (OSError, ValueError):
            exists = False

        if not exists:
            return {
                "status": "error",
                "error": f"Log file not found for job {job_id}"
            }

        try:
            with open(log_file, 'r') as f:
                lines = f.readlines()

            # Get requested lines
            if tail > 0:
                selected_lines = lines[-tail:]
            else:
                selected_lines = lines

            return {
                "status": "success",
                "job_id": job_id,
                "log_lines": [line.rstrip() for line in selected_lines],
                "total_lines": len(lines),
                "showing_lines": len(selected_lines)
            }

        except Exception as e:
            return {
                "status": "error",
                "error": f"Failed to read log: {e}"
            }

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a running job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if metadata.status not in [JobStatus.PENDING, JobStatus.RUNNING]:
            return {
                "status": "error",
                "error": f"Cannot cancel job in status: {metadata.status.value}"
            }

        # Persist the terminal state *before* terminating: the worker thread is
        # unblocked by terminate() and could otherwise save FAILED last.
        metadata.status = JobStatus.CANCELLED
        metadata.completed_at = datetime.now().isoformat()
        metadata.error = None
        self._save_metadata(job_id, metadata)

        # Terminate process if running
        with self._lock:
            if job_id in self._running_jobs:
                try:
                    process = self._running_jobs[job_id]
                    process.terminate()
                    # Give it a moment to terminate gracefully
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()  # Force kill if needed
                except Exception as e:
                    return {"status": "error", "error": f"Failed to terminate process: {e}"}

        return {
            "status": "success",
            "message": f"Job {job_id} cancelled successfully",
            "job_id": job_id
        }

    def list_jobs(self, status: Optional[str] = None, limit: int = 50) -> Dict[str, Any]:
        """List jobs, optionally filtered by status."""
        try:
            jobs = []

            # Scan job directories
            for job_dir in self.jobs_dir.iterdir():
                if job_dir.is_dir() and len(job_dir.name) == 8:  # Job ID format
                    metadata = self._load_metadata(job_dir.name)
                    if metadata:
                        # Filter by status if specified
                        if status is None or metadata.status.value == status:
                            job_info = {
                                "job_id": metadata.job_id,
                                "job_name": metadata.job_name,
                                "status": metadata.status.value,
                                "submitted_at": metadata.submitted_at,
                                "started_at": metadata.started_at,
                                "completed_at": metadata.completed_at,
                                "progress": metadata.progress
                            }

                            # Add runtime for running jobs
                            if metadata.status == JobStatus.RUNNING and metadata.started_at:
                                started = datetime.fromisoformat(metadata.started_at)
                                runtime = (datetime.now() - started).total_seconds()
                                job_info["runtime_seconds"] = runtime

                            jobs.append(job_info)

            # Sort by submission time (newest first)
            jobs.sort(key=lambda x: x["submitted_at"], reverse=True)

            # Apply limit
            if limit > 0:
                jobs = jobs[:limit]

            return {
                "status": "success",
                "jobs": jobs,
                "total_jobs": len(jobs),
                "filter_status": status
            }

        except Exception as e:
            return {
                "status": "error",
                "error": f"Failed to list jobs: {e}"
            }

    def cleanup_old_jobs(self, days: int = 30, delete: bool = False) -> Dict[str, Any]:
        """List job directories older than ``days`` (and delete them on request).

        Dry-run by default (R13): nothing is removed unless ``delete=True`` is
        passed explicitly. Only jobs with a ``completed_at`` older than the
        cutoff are candidates, so pending/running jobs are never touched.
        """
        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
        candidates, deleted = [], []

        try:
            for job_dir in sorted(self.jobs_dir.iterdir()):
                if not job_dir.is_dir():
                    continue
                metadata = self._load_metadata(job_dir.name)
                if not metadata or not metadata.completed_at:
                    continue
                if datetime.fromisoformat(metadata.completed_at).timestamp() < cutoff:
                    candidates.append(job_dir.name)

            if delete:
                import shutil
                for job_id in candidates:
                    shutil.rmtree(self.jobs_dir / job_id)
                    deleted.append(job_id)

            return {
                "status": "success",
                "dry_run": not delete,
                "candidates": candidates,
                "deleted_jobs": deleted,
                "message": (f"{len(candidates)} job(s) older than {days} days"
                            + (" deleted" if delete else " (dry run)")),
            }

        except Exception as e:
            return {"status": "error", "error": f"Failed to cleanup jobs: {e}"}

    def _save_metadata(self, job_id: str, metadata: JobMetadata):
        """Save job metadata to disk."""
        meta_file = self.jobs_dir / job_id / "metadata.json"
        meta_file.parent.mkdir(parents=True, exist_ok=True)

        # Convert to dict for JSON serialization
        meta_dict = {
            "job_id": metadata.job_id,
            "job_name": metadata.job_name,
            "script_path": metadata.script_path,
            "args": metadata.args,
            "status": metadata.status.value,
            "submitted_at": metadata.submitted_at,
            "started_at": metadata.started_at,
            "completed_at": metadata.completed_at,
            "error": metadata.error,
            "progress": metadata.progress,
            "warning": metadata.warning
        }

        # Write to a per-thread temp file then replace atomically, so a
        # concurrent reader never sees a half-written metadata.json.
        tmp_file = meta_file.with_suffix(f".json.tmp-{os.getpid()}-{threading.get_ident()}")
        try:
            with open(tmp_file, 'w') as f:
                json.dump(meta_dict, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_file, meta_file)
        finally:
            if tmp_file.exists():
                try:
                    tmp_file.unlink()
                except OSError:
                    pass

    def _load_metadata(self, job_id: str) -> Optional[JobMetadata]:
        """Load job metadata from disk.

        The path is built defensively: a caller may hand a non-string job_id
        (None, an int, ...), which used to raise TypeError before the try below
        instead of returning the documented error payload (BUG-DH).
        """
        try:
            meta_file = self.jobs_dir / str(job_id) / "metadata.json"
            exists = meta_file.exists()
        except (OSError, ValueError):
            return None
        if not exists:
            return None

        try:
            with open(meta_file, 'r') as f:
                meta_dict = json.load(f)

            return JobMetadata(
                job_id=meta_dict["job_id"],
                job_name=meta_dict["job_name"],
                script_path=meta_dict["script_path"],
                args=meta_dict["args"],
                status=JobStatus(meta_dict["status"]),
                submitted_at=meta_dict["submitted_at"],
                started_at=meta_dict.get("started_at"),
                completed_at=meta_dict.get("completed_at"),
                error=meta_dict.get("error"),
                progress=meta_dict.get("progress", 0.0),
                warning=meta_dict.get("warning")
            )

        except Exception:
            return None


# Global job manager instance
job_manager = JobManager()