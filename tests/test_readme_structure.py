"""The Project Structure block must mention the shipped top-level items (BUG-BD).

It listed src/, scripts/, configs/ and examples/data/ but omitted tests/,
reports/, quick_setup.sh, requirements.txt and LICENSE -- all referenced
elsewhere in the README.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["tests/", "reports/", "quick_setup.sh", "requirements.txt", "LICENSE"]


def _structure_block():
    readme = (ROOT / "README.md").read_text()
    return readme.split("### Project Structure", 1)[1].split("```", 2)[1]


def test_structure_block_lists_shipped_top_level_items():
    block = _structure_block()
    missing = [item for item in REQUIRED if item not in block]
    assert not missing, f"Project Structure omits: {missing}"


def test_those_top_level_items_really_exist():
    for item in REQUIRED:
        assert (ROOT / item.rstrip("/")).exists(), item
