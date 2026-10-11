"""Example scripts must not silently mishandle unprocessable inputs (BUG-BE/BF).

use_case_3 raised KeyError: 'cai' and, after that was guarded, still exited 0
when every organism failed. use_case_4 counted an unprocessed sequence as
"processed" with CAI/MFE of 0 and also exited 0.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "examples"))
sys.path.insert(0, str(ROOT / "scripts"))


def test_uc3_rejects_incomplete_records():
    import use_case_3_codon_usage_optimization as uc3

    with pytest.raises(RuntimeError) as exc:
        uc3._ensure_results_complete([{"input_protein": "X"}])
    assert "no usable result" in str(exc.value).lower()


def test_uc3_accepts_complete_records():
    import use_case_3_codon_usage_optimization as uc3

    assert uc3._ensure_results_complete([{"mrna_sequence": "AUGA", "cai": 0.7}]) is None


def test_uc4_parser_drops_unprocessed_sequences():
    import use_case_4_batch_processing as uc4

    output = (
        ">p1\n"
        "mRNA sequence: AUGAACGAU\n"
        "mRNA folding free energy: -1.10 kcal/mol; mRNA CAI: 0.695\n"
        ">spike\n"
    )
    records = uc4.parse_batch_output(output, [("p1", "MNDTEAI"), ("spike", "MFVF")], 0.0, 1.0, False)
    assert [r["sequence_id"] for r in records] == ["p1"]
