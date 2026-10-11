"""Numeric metric claims in the docs must match measurements (BUG-CA).

examples/README.md claimed MFE "typical range: -50 to 0 kcal/mol", but a
238 aa protein measures ~-430 kcal/mol -- MFE scales with length.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_mfe_range_claim_is_length_qualified():
    text = (ROOT / "examples" / "README.md").read_text()
    section = text.split("### Minimum Free Energy", 1)[1].split("###", 1)[0]
    assert "-50 to 0" not in section
    assert "length" in section.lower()


def test_main_readme_does_not_claim_a_fixed_mfe_range():
    assert "-50 to 0" not in (ROOT / "README.md").read_text()
