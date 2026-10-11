"""tests/test_prompts.md's Expected Behaviors must match reality (BUG-CM).

It claimed sync tools run "typically < 30s" (a 300 aa input takes ~68 s),
that CSV is an input format (feeding a CSV to batch_processing fails with
"No sequences found"), and that original file permissions are preserved
(no such code exists).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "tests" / "test_prompts.md"


def _section():
    return DOC.read_text().split("## Expected Behaviors", 1)[1].split("\n## ", 1)[0]


def test_no_blanket_sync_under_30s_claim():
    assert "< 30s" not in _section()


def test_csv_is_not_claimed_as_an_input_format():
    text = _section().lower()
    assert "input formats (fasta, txt, csv)" not in text
    assert "output" in text  # the correction must say CSV is an output


def test_no_unfounded_permission_preservation_claim():
    assert "preserve original file permissions" not in _section().lower()
