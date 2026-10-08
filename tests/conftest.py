"""Make the project's src/ and scripts/ importable for the test suite.

Insertion order is deliberate: src/ must win over scripts/lib/ so that
``import utils`` resolves to src/utils.py, not scripts/lib/utils.py.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for extra in (ROOT / "scripts" / "lib", ROOT / "scripts", ROOT / "src"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))
