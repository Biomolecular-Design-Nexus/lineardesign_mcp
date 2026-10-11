"""Very long inputs must fail with a clear message, not KeyError (BUG-AW).

The LinearDesign binary silently emits no mRNA for very long sequences
(measured: 300 aa works, 600 aa exceeds 200 s, 1273 aa prints only the
"Input protein" line and exits 0), after which the wrapper raised a bare
KeyError: 'mrna_sequence'.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(script, name):
    sys.path.insert(0, str(ROOT / "scripts"))
    module = __import__(script)
    return getattr(module, name)


@pytest.mark.parametrize("script", [
    "single_optimization", "lambda_optimization",
    "codon_usage_optimization", "batch_processing",
])
def test_empty_parse_raises_a_clear_error(script):
    ensure = _load(script, "_ensure_mrna_present")
    with pytest.raises(RuntimeError) as exc:
        ensure([{"input_protein": "X"}])
    message = str(exc.value).lower()
    assert "no mrna" in message and "long" in message


def test_valid_records_pass_through():
    ensure = _load("single_optimization", "_ensure_mrna_present")
    record = {"mrna_sequence": "AUGAAC"}
    assert ensure(record) is record
