"""The unused response helpers must be documented, not silently misleading (BUG-AR).

src/utils.format_error_response would add an `error_type` key, but no live
tool returns one (README/step6 document {"status","error"}). The helpers have
zero callers, so they are annotated rather than left looking active.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_unused_response_helpers_are_flagged():
    text = (ROOT / "src" / "utils.py").read_text()
    marker = "helpers with no callers anywhere in the"
    assert marker in text
    assert text.index(marker) < text.index("def format_error_response(")


def test_note_covers_every_unused_helper():
    """BUG-BA: eight helpers have no callers; the note must list them."""
    text = (ROOT / "src" / "utils.py").read_text()
    for name in ["validate_input_file", "standardize_output_path", "safe_json_loads",
                 "format_error_response", "format_success_response", "load_config",
                 "estimate_processing_time", "count_sequences_in_file"]:
        assert name in text.split("def format_error_response", 1)[0], name
    assert "30 s sync/submit threshold" in text
