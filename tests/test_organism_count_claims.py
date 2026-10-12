"""No document may promise more organisms than are actually usable (BUG-BL).

Only human and yeast ship a codon table, and the codon CLI's --organism /
--organisms choices are limited to those, so ">3 organisms" is unreachable.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["README.md", "reports/step6_mcp_tools.md", "scripts/README.md",
        "examples/README.md", "src/server.py"]  # BUG-DN: src/ was not scanned


def _available_count():
    sys.path.insert(0, str(ROOT / "src"))
    import server
    return len(server.get_supported_organisms()["available_tables"])


def test_no_doc_claims_more_usable_organisms_than_exist():
    available = _available_count()
    problems = []
    for doc in DOCS:
        text = (ROOT / doc).read_text()
        for n in re.findall(r">\s*(\d+)\s*organisms", text):
            if int(n) >= available:
                problems.append((doc, f">{n} organisms", available))
    assert not problems, f"claims exceed the {available} usable organisms: {problems}"

