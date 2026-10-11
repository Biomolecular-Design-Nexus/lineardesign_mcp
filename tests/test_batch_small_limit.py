"""batch_process_small must enforce its documented sequence limit (BUG-BR).

Its docstring/error message say the sync tool is for <=100 sequences and that
larger inputs belong in submit_batch_processing, but the guard only checked the
`batch_size` *chunk* parameter, so a 150-sequence call was accepted.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def _fasta(tmp_path, n):
    path = tmp_path / f"many{n}.fasta"
    path.write_text("".join(f">s{i}\nMNDTEAI\n" for i in range(n)))
    return str(path)


def test_more_than_100_sequences_is_rejected(tmp_path):
    result = server.batch_process_small(input_data=_fasta(tmp_path, 150), output_format="json")
    assert result["status"] == "error"
    assert "submit_batch_processing" in result["error"]


def test_a_hundred_sequences_still_works(tmp_path):
    start = time.time()
    result = server.batch_process_small(input_data=_fasta(tmp_path, 100), output_format="json")
    assert result["status"] == "success", result
    assert len(result["results"]) == 100
    assert time.time() - start < 60


def test_the_batch_size_guard_still_applies():
    result = server.batch_process_small(
        input_data=str(ROOT / "examples/data/small_proteins.fasta"), batch_size=101)
    assert result["status"] == "error"
