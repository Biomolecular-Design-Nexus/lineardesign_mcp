"""λ must be described the way the binary behaves (BUG-DJ).

The docs said low λ focuses on codon usage (higher CAI) and high λ on
structure (lower MFE). Measured on a 40 aa sequence the opposite holds:
  λ=0 -> MFE -69.3, CAI 0.696     (structure-heavy)
  λ=5 -> MFE -52.3, CAI 0.980     (codon-heavy)
i.e. raising λ trades structure away for codon adaptation, so a reader who
tuned λ per the docs would go the wrong way.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPIKE = (ROOT / "examples/data/multiple_proteins.fasta").read_text()
SEQ = SPIKE.split(">spike_protein_fragment")[1].strip().splitlines()[0][:40]

DOCS = {
    "README.md": "λ = 0: Focus purely on codon optimization",
    "examples/README.md": "**Low λ (0-1)**: Focus on codon optimization (higher CAI)",
    "examples/use_case_2_lambda_optimization.py": "Lower lambda (0): Focus on codon optimization (higher CAI)",
}


def _metrics(lam):
    out = Path(tempfile.mkdtemp()) / "o.csv"
    subprocess.run(
        [sys.executable, "scripts/lambda_optimization.py", "--sequences", SEQ,
         "--lambda", str(lam), "--output", str(out)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    with open(out) as handle:
        row = next(csv.DictReader(handle))
    return float(row["folding_free_energy"]), float(row["cai"])


def test_measured_lambda_direction():
    mfe0, cai0 = _metrics(0)
    mfe5, cai5 = _metrics(5)
    assert cai5 > cai0, (cai0, cai5)          # higher λ -> better CAI
    assert mfe0 < mfe5, (mfe0, mfe5)          # λ=0 -> more negative (stable) MFE


def test_docs_do_not_describe_the_inverted_direction():
    problems = [doc for doc, phrase in DOCS.items() if phrase in (ROOT / doc).read_text()]
    assert not problems, f"docs still describe λ backwards: {problems}"
