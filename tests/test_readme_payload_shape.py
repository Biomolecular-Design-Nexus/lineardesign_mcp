"""README Workflow Example #1 must show the tool's real return shape (BUG-U).

The doc showed {"result": {"mRNA", "MFE", "CAI"}} but the tool actually returns
{"status","result":{"mrna_sequence","mrna_structure","folding_free_energy",
"energy_units","cai","input_protein"}, ...}.
"""
import json
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent


def _documented_shape():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("### 1. Quick Single Optimization", 1)[1]
    block = re.search(r"```json\s*(\{.*?\})\s*```", section, re.S)
    assert block, "no JSON shape block under Workflow Example 1"
    return json.loads(block.group(1))


def test_documented_shape_is_a_subset_of_the_real_payload():
    doc = _documented_shape()
    actual = server.optimize_single_sequence(input_data="MNDTEAI")

    assert set(doc) <= set(actual), f"doc top-level {set(doc)} not in {set(actual)}"
    assert "status" in doc, "documented payload omits the business status field"
    assert set(doc["result"]) <= set(actual["result"]), (
        f"doc result keys {set(doc['result'])} not in {set(actual['result'])}"
    )
    assert doc["result"]["mrna_sequence"] == actual["result"]["mrna_sequence"]


def test_documented_shape_uses_no_legacy_field_names():
    doc = _documented_shape()["result"]
    for legacy in ("mRNA", "MFE", "CAI"):
        assert legacy not in doc, f"legacy field name {legacy!r} still documented"
