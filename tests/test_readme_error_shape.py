"""README's documented error payload must match the real one (BUG-X).

The docs showed {"status","error","error_type"} but no tool ever returns
error_type -- the real error payloads are {"status","error"} only.
"""
import json
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent


def _documented_error():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("## Error Handling", 1)[1]
    block = re.search(r"```json\s*(\{.*?\})\s*```", section, re.S)
    assert block, "no JSON error block under Error Handling"
    return json.loads(block.group(1))


def test_documented_error_shape_is_a_subset_of_a_real_error():
    doc = _documented_error()
    actual = server.optimize_single_sequence(input_data="/nonexistent/sequences.fasta")
    assert actual["status"] == "error", actual
    assert set(doc) <= set(actual), (
        f"documented error keys {set(doc)} not in real {set(actual)}"
    )
