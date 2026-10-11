"""quick_setup.sh must not touch an environment that already exists (BUG-CP).

Re-running it is documented-friendly, but the script always tried
mamba/conda create first; on an existing conda env both fail and the chain
falls through to `python3 -m venv ./env`, which can overlay a venv on top of
the conda env.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "quick_setup.sh"


def test_existing_environment_is_left_alone(tmp_path):
    (tmp_path / "requirements.txt").write_text("fastmcp\n")
    (tmp_path / "quick_setup.sh").write_text(SCRIPT.read_text())
    env_bin = tmp_path / "env" / "bin"
    env_bin.mkdir(parents=True)
    (env_bin / "python").write_text("#!/bin/bash\nexit 0\n")
    (env_bin / "python").chmod(0o755)
    pip_log = tmp_path / "pip.log"
    (env_bin / "pip").write_text(f'#!/bin/bash\necho "$@" >> {pip_log}\n')
    (env_bin / "pip").chmod(0o755)

    stub = tmp_path / "stub"
    stub.mkdir()
    for name in ("mamba", "conda"):
        p = stub / name
        p.write_text(f'#!/bin/bash\necho "should-not-run-{name}" >> {tmp_path}/stub.log\nexit 1\n')
        p.chmod(0o755)

    proc = subprocess.run(
        ["bash", "quick_setup.sh"], cwd=str(tmp_path), capture_output=True, text=True,
        timeout=120, env={**os.environ, "PATH": f"{stub}:{os.environ['PATH']}"})

    assert proc.returncode == 0, proc.stderr[-300:]
    assert "existing environment" in proc.stdout.lower(), proc.stdout
    assert not (tmp_path / "stub.log").exists(), "tried to create an environment anyway"
    # dependencies are still (re)installed into the existing env
    assert pip_log.exists() and "requirements.txt" in pip_log.read_text()
