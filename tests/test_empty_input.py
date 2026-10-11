"""Empty input must fail clearly, never be silently mishandled (BUG-BY/BX).

- lambda/codon turned `--sequences ""` / `--protein ""` into the literal
  string "None" (via str(None)) and then blamed "very long sequences".
- batch_processing.py accepted an empty FASTA and exited 0 with no results.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
P = sys.executable

CASES = [
    ("single_optimization.py", ["--protein", ""]),
    ("lambda_optimization.py", ["--sequences", "", "--lambda", "1"]),
    ("codon_usage_optimization.py", ["--protein", "", "--organism", "human"]),
]


@pytest.mark.parametrize("script,args", CASES, ids=[c[0] for c in CASES])
def test_empty_sequence_argument_is_rejected_clearly(script, args):
    proc = subprocess.run([P, str(ROOT / "scripts" / script), *args],
                          cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    assert proc.returncode != 0
    combined = (proc.stdout + proc.stderr).lower()
    assert "no input" in combined or "empty" in combined, combined[-300:]
    assert "very long" not in combined  # must not blame the length limit


def test_empty_fasta_is_rejected(tmp_path):
    empty = tmp_path / "empty.fasta"
    empty.write_text("")
    proc = subprocess.run(
        [P, str(ROOT / "scripts" / "batch_processing.py"), "--input", str(empty), "--format", "json"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    assert proc.returncode != 0
    assert "no sequences" in (proc.stdout + proc.stderr).lower()
