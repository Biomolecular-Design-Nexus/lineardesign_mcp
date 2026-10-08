"""Make the project's src/ and scripts/ importable for the test suite."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for extra in (ROOT / "src", ROOT / "scripts", ROOT / "scripts" / "lib"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))
