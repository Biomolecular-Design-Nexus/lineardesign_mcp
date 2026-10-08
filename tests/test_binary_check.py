"""utils.check_lineardesign_binary must detect the real execution chain (BUG-F).

The real chain is: python2 -> repo/LinearDesign/lineardesign (wrapper) ->
repo/LinearDesign/bin/LinearDesign_2D. The old check looked for a
non-existent repo/LinearDesign/LinearDesign file and always reported
available=False.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from utils import check_lineardesign_binary, setup_environment

ROOT = Path(__file__).resolve().parent.parent


def test_binary_check_reports_the_real_chain_as_available():
    info = check_lineardesign_binary()
    assert info["available"] is True, info
    assert info["functional"] is True, info
    assert info["wrapper"].endswith("repo/LinearDesign/lineardesign")
    assert info["binary"].endswith("repo/LinearDesign/bin/LinearDesign_2D")
    assert Path(info["binary"]).is_file()


def test_setup_environment_returns_true_when_the_chain_is_present():
    assert setup_environment() is True
