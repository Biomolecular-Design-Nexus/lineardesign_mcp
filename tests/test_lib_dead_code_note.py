"""scripts/lib dead helpers must be documented, not silently misleading (BUG-BN).

read_fasta_with_ids / ensure_output_dir / merge_configs / safe_float /
safe_int have no callers anywhere in the repository.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = {
    "scripts/lib/io.py": ["read_fasta_with_ids", "ensure_output_dir"],
    "scripts/lib/utils.py": ["merge_configs", "safe_float", "safe_int"],
}


def test_uncalled_helpers_are_documented():
    for path, names in EXPECTED.items():
        text = (ROOT / path).read_text()
        header = text.split('"""')[1]
        for name in names:
            assert name in header, f"{path} does not flag {name} as uncalled"
