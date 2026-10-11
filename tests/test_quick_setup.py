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


def test_activation_hint_matches_the_environment_that_was_created():
    """BUG-BJ: the script always said 'conda activate ./env', even when it had
    fallen back to python3 -m venv."""
    text = SCRIPT.read_text()
    assert "conda activate ./env" in text
    assert "source ./env/bin/activate" in text
    assert "conda-meta" in text and "pyvenv.cfg" in text
