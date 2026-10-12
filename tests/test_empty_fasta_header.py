"""A bare '>' FASTA header must not crash the readers (BUG-DB).

`current_id = line[1:].split()[0]` raises IndexError for a header line that is
just ">". The upstream binary accepts such a header (it echoes ">" and returns
the mRNA), and examples/use_case_4 tolerates it, so the scripts should too --
with an empty id -- instead of dying with "list index out of range".
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def _readers():
    import batch_processing
    import codon_usage_optimization
    from lib import io

    return {
        "batch": batch_processing._read_fasta_file_with_ids,
        "codon": codon_usage_optimization._read_fasta_file_with_ids,
        "lib": io.read_fasta_with_ids,
    }


def test_bare_header_is_read_as_an_empty_id(tmp_path):
    f = tmp_path / "bare.fasta"
    f.write_text(">\nMNDTEAI\n>p2 description\nMLDQVNKLKYPEVSLT\n")
    for name, reader in _readers().items():
        assert reader(str(f)) == [("", "MNDTEAI"), ("p2", "MLDQVNKLKYPEVSLT")], name


def test_file_without_headers_still_yields_no_sequences(tmp_path):
    f = tmp_path / "plain.txt"
    f.write_text("MNDTEAI\nMLDQVNKLKYPEVSLT\n")
    for name, reader in _readers().items():
        assert reader(str(f)) == [], name


def test_tool_processes_a_bare_header_file(tmp_path):
    f = tmp_path / "bare.fasta"
    f.write_text(">\nMNDTEAI\n")
    result = server.batch_process_small(input_data=str(f), output_format="json")
    assert result["status"] == "success", result
    assert len(result["results"]) == 1
