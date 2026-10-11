"""quick_setup.sh must install the declared dependencies (BUG-AL).

It used to install `loguru`, which nothing imports, while the runtime manifest
(requirements.txt) went unused.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "quick_setup.sh"


def test_installs_the_declared_requirements():
    text = SCRIPT.read_text()
    assert "-r requirements.txt" in text


def test_does_not_install_unused_loguru():
    assert "loguru" not in SCRIPT.read_text()
