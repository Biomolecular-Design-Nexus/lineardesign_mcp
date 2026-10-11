"""The documented --output-dir filenames must match what the scripts write (BUG-CH).

scripts/README.md previously did not mention --output-dir at all; the table it
now carries is verified here by running each script for real.
"""
import re
import subprocess
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "scripts" / "README.md"
CASES = {
    "single_optimization.py": (["--protein", "MNDTEAI"], "single_optimization_results.txt"),
    "lambda_optimization.py": (["--sequences", "MNDTEAI", "--lambda", "1"], "lambda_optimization_results.csv"),
    "codon_usage_optimization.py": (["--protein", "MNDTEAI", "--organism", "human"],
                                    "codon_usage_optimization_results.txt"),
    "batch_processing.py": (["--input", "examples/data/small_proteins.fasta", "--format", "json"],
                            "batch_results.json"),
}


def test_documented_output_dir_filenames_match_reality(tmp_path):
    readme = README.read_text()
    assert "--output-dir" in readme, "scripts/README.md does not document --output-dir"
    for script, (args, expected) in CASES.items():
        out_dir = tmp_path / script
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script), *args, "--output-dir", str(out_dir)],
            cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        assert proc.returncode == 0, proc.stderr[-400:]
        produced = sorted(p.name for p in out_dir.iterdir())
        assert produced == [expected], f"{script}: produced {produced}"
        documented = expected if script != "batch_processing.py" else "batch_results."
        assert documented in readme, f"{script}: {documented} not documented"


def test_output_flag_rule_is_documented():
    """BUG-CJ/CL: the "no extension -> directory" rule is batch-only and must
    be documented both in batch's --help and (scoped) in the README."""
    readme = README.read_text()
    assert "`batch_processing.py` also accepts a directory" in readme
    help_text = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "batch_processing.py"), "--help"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=60).stdout
    assert "is a directory" in help_text


def test_output_directory_rule_is_scoped_to_batch():
    """BUG-CL: the "no extension -> directory" rule applies to batch only; the
    other three scripts always write the --output path as a file."""
    readme = README.read_text()
    assert "Only\n`batch_processing.py` also accepts a directory" in readme or \
        "Only\n`batch_processing.py`" in readme, readme[:0]
    idx = readme.index("`batch_processing.py` also accepts a directory")
    tail = readme[idx:idx + 400]
    assert "a path without one (`results`) is a" in tail

    # and the claim holds in practice for a suffix-less --output
    out = Path(tempfile.mkdtemp()) / "b"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "single_optimization.py"),
                    "--protein", "MNDTEAI", "--output", str(out)],
                   cwd=str(ROOT), capture_output=True, timeout=120)
    assert out.is_file()
