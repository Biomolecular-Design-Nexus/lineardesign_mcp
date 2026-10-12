"""The shared structure metrics and the batch script's inlined copy must agree.

scripts/lib/utils.calculate_structure_metrics() (unused by the runtime) and
batch_processing._enhance_result_metrics() compute the same structure numbers
two different ways; today they agree exactly, so pin that they cannot drift.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import batch_processing  # noqa: E402
from lib.utils import calculate_structure_metrics as shared  # noqa: E402

STRUCTURES = ["......(((.((....)))))", "(((..(........)..))).", ".....", "()()"]
KEYS = ("base_pairs", "paired_ratio", "unpaired_ratio", "structure_complexity")


@pytest.mark.parametrize("structure", STRUCTURES)
def test_shared_and_inlined_metrics_agree(structure):
    a = shared(structure)
    b = batch_processing._enhance_result_metrics({"mrna_structure": structure})
    for key in KEYS:
        assert a[key] == b[key], (structure, key, a[key], b[key])


def test_empty_structure_is_empty_metrics():
    assert shared("") == {}
