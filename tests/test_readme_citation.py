"""The Citation section must not be a placeholder (BUG-AI)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _citation():
    readme = (ROOT / "README.md").read_text()
    return readme.split("## Citation", 1)[1].split("\n## ", 1)[0]


def test_citation_has_a_real_reference():
    section = _citation()
    assert "[Original LinearDesign paper]" not in section
    assert re.search(r"10\.\d{4,9}/\S+", section), "no DOI in the citation"
    assert "nature" in section.lower()
