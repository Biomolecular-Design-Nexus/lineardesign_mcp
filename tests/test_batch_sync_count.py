"""batch_process_small's sequence count must mirror the script's parser (BUG-CW).

scripts/batch_processing._read_directory_fasta reads only *.fasta/*.fa, but
_count_batch_sequences counted EVERY file's lines, so a directory holding one
2-sequence FASTA plus a 150-line CSV was reported as 152 sequences and the
sync tool refused it -- while the script parses the same directory as 2
sequences and succeeds. A non-FASTA file contributes nothing.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def _mixed_dir(tmp_path):
    (tmp_path / "small.fasta").write_text(">p1\nMNDTEAI\n>p2\nMLDQVNKLKYPEVSLT\n")
    (tmp_path / "notes.csv").write_text("\n".join(f"row{i},v{i}" for i in range(150)) + "\n")
    return tmp_path


def test_directory_count_ignores_non_fasta_files(tmp_path):
    d = _mixed_dir(tmp_path)
    assert server._count_batch_sequences(str(d)) == 2


def test_sync_batch_accepts_a_small_mixed_directory(tmp_path):
    d = _mixed_dir(tmp_path)
    result = server.batch_process_small(input_data=str(d), output_format="json")
    assert result["status"] == "success", result
    assert len(result["results"]) == 2


def test_non_fasta_file_contributes_no_sequences(tmp_path):
    f = tmp_path / "sequences.txt"
    f.write_text("MNDTEAI\nMLDQVNKLKYPEVSLT\n")
    assert server._count_batch_sequences(str(f)) == 0


def test_fasta_file_count_matches_records(tmp_path):
    f = tmp_path / "two.fasta"
    f.write_text(">p1\nMNDTEAI\n>p2\nMLDQVNKLKYPEVSLT\n")
    assert server._count_batch_sequences(str(f)) == 2
