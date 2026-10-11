"""validate_protein_sequence's edge cases must be sane (BUG-BW).

An empty (or whitespace-only) input was reported as a VALID protein because
all() over an empty sequence is True, even though the configs declare
sequence_validation.min_length = 1. A trailing newline -- the normal shape of
a sequence read from a file, which the scripts strip -- was reported invalid.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def _valid(seq):
    result = server.validate_protein_sequence(seq)
    assert result["status"] == "success", result
    return result["valid"]


def test_empty_and_whitespace_are_invalid():
    assert _valid("") is False
    assert _valid("   ") is False
    assert _valid("\n") is False


def test_surrounding_whitespace_is_tolerated():
    assert _valid("MNDTEAI\n") is True
    assert _valid("  MNDTEAI  ") is True


def test_invalid_characters_still_rejected():
    assert _valid("XYZ123") is False
    assert _valid("M N D") is False


def test_valid_sequences_still_accepted():
    assert _valid("MNDTEAI") is True
    assert _valid("mndteai") is True
