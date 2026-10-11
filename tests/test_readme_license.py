"""The License section must be self-contained (BUG-AH).

It said "Please refer to the repository license for details", but this repo
has no LICENSE file; and repo/LinearDesign/license.txt is not shipped either
(repo/ is gitignored), so the terms must be stated inline.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _license_section():
    readme = (ROOT / "README.md").read_text()
    return readme.split("## License", 1)[1].split("\n## ", 1)[0]


def test_license_section_states_the_terms_inline():
    section = _license_section().lower()
    assert "academic" in section and "commercial" in section
    assert "redistribution" in section


def test_license_section_does_not_dangle():
    section = _license_section().lower()
    assert "refer to the repository license" not in section
    if re.search(r"\blicense\b", section) and not (ROOT / "LICENSE").exists():
        # referencing a licence file is only allowed if the file exists
        assert "no separate licence file" in section or "license.txt" in section
