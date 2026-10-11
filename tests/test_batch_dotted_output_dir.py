"""--output-dir must work even when the directory name contains a dot (BUG-CI).

_save_batch_output decided file-vs-directory from Path.suffix, so
`--output-dir /tmp/tmp.XXXX` was treated as the FILE "tmp.XXXX": the artifacts
were written to /tmp/tmp.json instead (with a risk of clobbering that path).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BATCH = ROOT / "scripts" / "batch_processing.py"
FASTA = "examples/data/small_proteins.fasta"


def _run(out_dir, fmt="json"):
    return subprocess.run(
        [sys.executable, str(BATCH), "--input", FASTA, "--format", fmt,
         "--output-dir", str(out_dir)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300)


def test_dotted_output_dir_receives_the_artifacts(tmp_path):
    out = tmp_path / "v1.0"          # dotted directory name
    proc = _run(out)
    assert proc.returncode == 0, proc.stderr[-400:]
    assert sorted(p.name for p in out.iterdir()) == ["batch_results.json"]
    # nothing may be written to the "extension-stripped" sibling
    assert not (tmp_path / "v1.json").exists(), "artifacts leaked to a sibling path"
    assert not (tmp_path / "v1").exists()


def test_plain_output_dir_still_works(tmp_path):
    out = tmp_path / "out"
    proc = _run(out)
    assert proc.returncode == 0, proc.stderr[-400:]
    assert sorted(p.name for p in out.iterdir()) == ["batch_results.json"]


def test_output_file_still_works(tmp_path):
    target = tmp_path / "b.json"
    proc = subprocess.run(
        [sys.executable, str(BATCH), "--input", FASTA, "--format", "json", "--output", str(target)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0
    assert target.is_file()
