"""Every script must accept --output-dir (what src/server.py's submit_* pass). (BUG-J)

src/server.py builds job args with "output_dir" and the job manager maps it to
--output-dir, but the scripts only accepted --output, so every async job died
with "unrecognized arguments: --output-dir".
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

CASES = {
    "single_optimization.py": ["--protein", "MNDTEAI"],
    "lambda_optimization.py": ["--sequences", "MNDTEAI", "--lambda", "1"],
    "codon_usage_optimization.py": ["--protein", "MNDTEAI", "--organism", "human"],
    "batch_processing.py": ["--input", str(ROOT / "examples/data/small_proteins.fasta"), "--format", "json"],
}


@pytest.mark.parametrize("script,extra", CASES.items())
def test_script_writes_into_output_dir(script, extra, tmp_path):
    out_dir = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *extra, "--output-dir", str(out_dir)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert out_dir.is_dir()
    assert list(out_dir.iterdir()), f"{script} wrote nothing into {out_dir}"


@pytest.mark.parametrize("script,extra", CASES.items())
def test_output_and_output_dir_are_mutually_exclusive(script, extra, tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *extra,
         "--output", str(tmp_path / "f"), "--output-dir", str(tmp_path / "d")],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode != 0
    assert "not allowed with" in proc.stderr or "mutually exclusive" in proc.stderr.lower()
