"""tests/test_prompts.md's claims must match reality (BUG-CM, BUG-CR).

BUG-CM: the file claimed sync tools run "typically < 30s" (a 300 aa input
takes ~68 s), that CSV is an input format (feeding a CSV to batch_processing
fails with "No sequences found"), and that original file permissions are
preserved (no such code exists).

BUG-CR: this guard only scanned the "Expected Behaviors" section, so the same
"< 30s" claim survived in "Success Criteria"; scan the whole document.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "tests" / "test_prompts.md"


def _text():
    return DOC.read_text()


def test_no_blanket_sync_under_30s_claim():
    # Whole file: the claim was cut from "Expected Behaviors" (BUG-CM) but
    # survived in "Success Criteria" until BUG-CR.
    text = _text()
    assert "< 30s" not in text
    assert "sync < 30" not in text


def test_csv_is_not_claimed_as_an_input_format():
    text = _text().lower()
    assert "input formats (fasta, txt, csv)" not in text
    assert "output" in text  # the correction must say CSV is an output


def test_no_unfounded_permission_preservation_claim():
    assert "preserve original file permissions" not in _text().lower()
