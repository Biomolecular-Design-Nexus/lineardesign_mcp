"""scripts/lib dead helpers must be documented, not silently misleading.

BUG-BN flagged read_fasta_with_ids / ensure_output_dir / merge_configs /
safe_float / safe_int.  BUG-CZ: scripts/lib/io.py is actually uncalled in its
ENTIREty (nothing imports lib.io except the package re-export), so the note
must say so instead of claiming "the scripts use the other helpers here".
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = {
    "scripts/lib/io.py": ["load_json", "save_json", "read_fasta_file",
                      "read_fasta_with_ids", "write_fasta_file", "ensure_output_dir"],
    "scripts/lib/utils.py": ["merge_configs", "safe_float", "safe_int"],
}


def test_uncalled_helpers_are_documented():
    for path, names in EXPECTED.items():
        text = (ROOT / path).read_text()
        header = text.split('"""')[1]
        for name in names:
            assert name in header, f"{path} does not flag {name} as uncalled"
