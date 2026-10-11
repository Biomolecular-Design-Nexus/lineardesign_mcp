"""The unused response helpers must be documented, not silently misleading (BUG-AR).

src/utils.format_error_response would add an `error_type` key, but no live
tool returns one (README/step6 document {"status","error"}). The helpers have
zero callers, so they are annotated rather than left looking active.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_unused_response_helpers_are_flagged():
    text = (ROOT / "src" / "utils.py").read_text()
    marker = "the two helpers below have no callers"
    assert marker in text
    assert text.index(marker) < text.index("def format_error_response(")
