"""README must not advertise organisms that ship without a codon table (BUG-Z).

Features and the Supported Organisms table listed human/yeast/ecoli/mouse,
but only human and yeast have bundled tables (the codon CLI's --organism
choices are {human, yeast}); ecoli/mouse need a custom --codon-table.
"""
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent


def _documented_organisms():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("## Supported Organisms", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\|\s*`([a-z]+)`\s*\|([^|]*)\|([^|]*)\|", section, re.M)
    return {code: (organism.strip(), availability.strip()) for code, organism, availability in rows}


def test_documented_organisms_match_the_declared_list():
    real = server.get_supported_organisms()
    assert set(_documented_organisms()) == set(real["supported_organisms"])


def test_availability_column_reflects_bundled_tables():
    real = server.get_supported_organisms()
    bundled = set(real["available_tables"])
    for code, (_organism, availability) in _documented_organisms().items():
        if code in bundled:
            assert "✅" in availability, f"{code} is bundled but not marked available"
        else:
            assert "custom" in availability.lower(), (
                f"{code} has no bundled table; docs must say a custom table is needed"
            )
