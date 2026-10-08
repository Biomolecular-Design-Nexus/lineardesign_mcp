"""Async job manager for the LinearDesign MCP server.

The manager runs the ``scripts/*.py`` entry points in a background thread,
persists per-job metadata under ``jobs/<job_id>/`` and exposes the five MCP
job tools (submit/status/result/log/cancel/list).

It also owns the translation between the MCP job-argument vocabulary used by
``src/server.py`` and the concrete CLI flags the scripts accept
(``output_dir`` -> ``--output-dir``, ``lambda_range`` -> ``--lambda-range`` ...),
so the async tools run exactly the same code paths as the sync tools.
"""

import json
import os
import subprocess
import sys
import threading
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

# src/jobs/manager.py -> src/ -> <project root>
SRC_DIR = Path(__file__).resolve().parent.parent
MCP_ROOT = SRC_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"


class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


#: Metadata/log files that are never treated as script payloads.
_INTERNAL_FILES = {"metadata.json", "job.log"}


def build_command(script_path: str, args: Dict[str, Any]) -> List[str]:
    """Translate MCP job arguments into the script's CLI invocation.

    Argument names map onto the scripts' real flags; booleans become
    presence-only flags; ``lambda_range`` may be a comma string or a list and
    expands to the three ``--lambda-range START STOP STEP`` values.
    """
    cmd: List[str] = [sys.executable, str(script_path)]

    for key, value in args.items():
        if value is None:
            continue

        if key == "lambda_range":
            parts = value.split(",") if isinstance(value, str) else [str(v) for v in value]
            cmd.extend(["--lambda-range", *[str(p).strip() for p in parts]])
        elif isinstance(value, bool):
            if value:
                cmd.append(f"--{key.replace('_', '-')}")
        elif key == "output_dir":
            cmd.extend(["--output-dir", str(value)])
        elif key == "output_file":
            cmd.extend(["--output", str(value)])
        else:
            cmd.extend([f"--{key.replace('_', '-')}", str(value)])

    return cmd


class JobManager:
    """Manages asynchronous job execution for LinearDesign."""

    def __init__(self, jobs_dir: Optional[Path] = None):
        self.jobs_dir = Path(jobs_dir) if jobs_dir else MCP_ROOT / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._running_jobs: Dict[str, subprocess.Popen] = {}

    # -- public API ---------------------------------------------------------
    def submit_job(self, script_path: str, args: Dict[str, Any], job_name: Optional[str] = None) -> Dict[str, Any]:
        """Submit a job for background execution and return its job id."""
        job_id = str(uuid.uuid4())[:8]
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        metadata = {
            "job_id": job_id,
            "job_name": job_name or f"job_{job_id}",
            "script": script_path,
            "args": args,
            "output_dir": args.get("output_dir"),
            "status": JobStatus.PENDING.value,
            "submitted_at": datetime.now().isoformat(),
            "started_at": None,
            "completed_at": None,
            "error": None,
        }
        self._save_metadata(job_id, metadata)
        self._start_job(job_id, script_path, dict(args), job_dir)

        return {
            "status": "submitted",
            "job_id": job_id,
            "message": f"Job submitted. Use get_job_status('{job_id}') to check progress.",
        }

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        info = {
            "status": metadata["status"],
            "job_id": metadata["job_id"],
            "job_name": metadata.get("job_name"),
            "submitted_at": metadata.get("submitted_at"),
            "started_at": metadata.get("started_at"),
            "completed_at": metadata.get("completed_at"),
        }
        if metadata.get("error"):
            info["error"] = metadata["error"]
        return info

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if metadata["status"] != JobStatus.COMPLETED.value:
            return {
                "status": "error",
                "error": f"Job not completed. Current status: {metadata['status']}",
            }

        artifacts = []
        seen = set()
        for directory in self._result_dirs(metadata):
            if not directory.is_dir():
                continue
            for path in sorted(directory.iterdir()):
                if path.is_file() and path.name not in _INTERNAL_FILES and path.resolve() not in seen:
                    seen.add(path.resolve())
                    artifacts.append(path)
        if not artifacts:
            return {"status": "error", "error": "No result files found"}

        # Prefer a structured JSON payload when the script produced one.
        for path in artifacts:
            if path.suffix == ".json":
                try:
                    with open(path) as handle:
                        return {"status": "success", "result": json.load(handle), "output_file": str(path)}
                except (ValueError, OSError):
                    continue

        text_artifacts = {}
        for path in artifacts:
            try:
                text_artifacts[path.name] = path.read_text()
            except (OSError, UnicodeDecodeError):
                continue

        return {
            "status": "success",
            "result": {
                "output_files": [str(p) for p in artifacts],
                "text": text_artifacts,
            },
            "output_file": str(artifacts[0]),
        }

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        log_file = self.jobs_dir / job_id / "job.log"
        if not log_file.exists():
            return {"status": "error", "error": f"Log not found for job {job_id}"}

        try:
            lines = log_file.read_text().splitlines(keepends=True)
        except OSError as exc:
            return {"status": "error", "error": f"Failed to read log: {exc}"}

        selected = lines[-tail:] if tail and tail > 0 else lines
        return {"status": "success", "job_id": job_id, "log_lines": selected, "total_lines": len(lines)}

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        process = self._running_jobs.get(job_id)
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if process is not None and process.poll() is None:
            try:
                # Record the terminal state *before* terminating, so the worker
                # thread (unblocked by terminate) can never persist `failed`
                # over a cancellation.
                metadata["status"] = JobStatus.CANCELLED.value
                metadata["completed_at"] = datetime.now().isoformat()
                metadata.pop("error", None)
                self._save_metadata(job_id, metadata)
                process.terminate()
                return {"status": "success", "message": f"Job {job_id} cancelled"}
            except OSError as exc:
                return {"status": "error", "error": f"Failed to cancel job: {exc}"}

        return {"status": "error", "error": f"Job {job_id} is not running (status: {metadata['status']})"}

    def list_jobs(self, status: Optional[str] = None) -> Dict[str, Any]:
        jobs = []
        try:
            for job_dir in self.jobs_dir.iterdir():
                if not job_dir.is_dir():
                    continue
                metadata = self._load_metadata(job_dir.name)
                if not metadata:
                    continue
                if status is not None and metadata["status"] != status:
                    continue
                script = metadata.get("script") or ""
                jobs.append({
                    "job_id": metadata["job_id"],
                    "job_name": metadata.get("job_name"),
                    "status": metadata["status"],
                    "submitted_at": metadata.get("submitted_at"),
                    "script": Path(script).name if script else "unknown",
                })
            jobs.sort(key=lambda item: item.get("submitted_at") or "", reverse=True)
            return {"status": "success", "jobs": jobs, "total": len(jobs)}
        except OSError as exc:
            return {"status": "error", "error": f"Failed to list jobs: {exc}"}

    # -- internals ----------------------------------------------------------
    def _result_dirs(self, metadata: Dict[str, Any]) -> List[Path]:
        """Directories that may hold a job's artifacts: job dir + caller output_dir."""
        dirs = [self.jobs_dir / metadata["job_id"]]
        supplied = metadata.get("output_dir")
        if supplied:
            candidate = Path(supplied)
            if candidate.resolve() not in {d.resolve() for d in dirs}:
                dirs.append(candidate)
        return dirs

    def _start_job(self, job_id: str, script_path: str, args: Dict[str, Any], job_dir: Path) -> None:
        def run_job() -> None:
            metadata = self._load_metadata(job_id) or {}
            metadata["status"] = JobStatus.RUNNING.value
            metadata["started_at"] = datetime.now().isoformat()
            self._save_metadata(job_id, metadata)

            try:
                cmd = build_command(script_path, args)
                # Send artifacts to the caller-supplied dir, else to the job dir.
                if "--output-dir" not in cmd and "--output" not in cmd:
                    cmd.extend(["--output-dir", str(job_dir)])

                log_file = job_dir / "job.log"
                with open(log_file, "w") as log:
                    process = subprocess.Popen(
                        cmd,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(MCP_ROOT),
                    )
                    self._running_jobs[job_id] = process
                    returncode = process.wait()

                metadata = self._load_metadata(job_id) or metadata
                if metadata.get("status") == JobStatus.CANCELLED.value:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata.pop("error", None)
                elif returncode == 0:
                    metadata["status"] = JobStatus.COMPLETED.value
                    metadata.pop("error", None)
                else:
                    metadata["status"] = JobStatus.FAILED.value
                    metadata["error"] = f"Process exited with code {returncode}"
            except Exception as exc:  # noqa: BLE001 - record any launch failure on the job
                metadata["status"] = JobStatus.FAILED.value
                metadata["error"] = str(exc)
            finally:
                latest = self._load_metadata(job_id) or {}
                if latest.get("status") == JobStatus.CANCELLED.value:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata.pop("error", None)
                metadata["completed_at"] = datetime.now().isoformat()
                self._save_metadata(job_id, metadata)
                self._running_jobs.pop(job_id, None)

        threading.Thread(target=run_job, daemon=True).start()

    def _save_metadata(self, job_id: str, metadata: Dict[str, Any]) -> None:
        meta_file = self.jobs_dir / job_id / "metadata.json"
        meta_file.parent.mkdir(parents=True, exist_ok=True)
        # Write to a sibling temp file and atomically replace, so a concurrent
        # reader (get_job_status, list_jobs) never sees a torn JSON document.
        tmp_file = meta_file.with_suffix(f".json.tmp-{os.getpid()}-{threading.get_ident()}")
        try:
            with open(tmp_file, "w") as handle:
                json.dump(metadata, handle, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_file, meta_file)
        except OSError as exc:
            print(f"Warning: Failed to save metadata for job {job_id}: {exc}")
        finally:
            if tmp_file.exists():
                try:
                    tmp_file.unlink()
                except OSError:
                    pass

    def _load_metadata(self, job_id: str) -> Optional[Dict[str, Any]]:
        meta_file = self.jobs_dir / job_id / "metadata.json"
        if not meta_file.exists():
            return None
        try:
            with open(meta_file) as handle:
                return json.load(handle)
        except (OSError, ValueError) as exc:
            print(f"Warning: Failed to load metadata for job {job_id}: {exc}")
            return None


# Global job manager used by the MCP server.
job_manager = JobManager()
