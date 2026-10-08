"""The validate_protein_sequence tool must not be shadowed by src/utils.py (BUG-P).

src/server.py did `sys.path.append(scripts/lib); from utils import
validate_protein_sequence`, but server.py also puts src/ on sys.path, so
`utils` resolved to src/utils.py (which has no such function) and the tool
always returned {"status": "error", ...}.
"""
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent


def test_validate_tool_accepts_a_valid_sequence():
    res = server.validate_protein_sequence("MNDTEAI")
    assert res["status"] == "success", res
    assert res["valid"] is True
    assert res["length"] == 7


def test_validate_tool_rejects_an_invalid_sequence():
    res = server.validate_protein_sequence("XYZ123")
    assert res["status"] == "success", res
    assert res["valid"] is False
    assert res["issues"]


def test_server_imports_the_validation_helper_unambiguously():
    src = (ROOT / "src" / "server.py").read_text()
    assert not re.search(r"^\s*from utils import validate_protein_sequence", src, re.M)
