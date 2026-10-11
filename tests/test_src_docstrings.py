"""src/*.py docstrings must not contradict the implementation (BUG-AQ).

They still carried the pre-fix performance figures, the legacy
mRNA/MFE/CAI field names and the protein=/sequences= call examples, none of
which match the code.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = [
    r"~0\.003s", r"~0\.045s", r"~0\.05s",
    r'"mRNA":', r'"MFE":', r'"CAI":',
    r"optimize_lambda_tuning\(sequences",
    r"optimize_codon_usage\(protein",
    r"optimize_single_sequence\(protein",
]


def test_src_docstrings_are_free_of_stale_examples():
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text()
        for pattern in FORBIDDEN:
            if re.search(pattern, text):
                hits.append(f"{path.relative_to(ROOT)}: {pattern}")
    assert not hits, hits
