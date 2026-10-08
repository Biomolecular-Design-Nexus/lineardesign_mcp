"""README Key Metrics must describe fields the tools actually return (BUG-AA).

The list claimed a "GC Content" metric, but no tool result contains any GC
field; the other three metrics do exist.
"""
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
# documented metric -> the payload key that delivers it
FIELD_FOR_METRIC = {
    "CAI": "cai",
    "MFE": "folding_free_energy",
    "Structure": "mrna_structure",
    "GC Content": "gc_content",
}


def _metric_names():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("### Key Metrics", 1)[1].split("\n## ", 1)[0]
    return {name for name in FIELD_FOR_METRIC if name.lower() in section.lower()}


def test_documented_metrics_have_backing_fields():
    available = set(server.optimize_single_sequence(input_data="MNDTEAI")["result"])
    missing = [name for name in _metric_names() if FIELD_FOR_METRIC[name] not in available]
    assert not missing, f"README documents metrics with no backing field: {missing}"
