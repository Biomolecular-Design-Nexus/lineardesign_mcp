"""The README-promised examples/data fixtures must exist and be well-formed (BUG-C)."""
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parent.parent / "examples" / "data"
EXPECTED_FILES = [
    "single_protein.txt",
    "small_proteins.fasta",
    "test_sequences.fasta",
    "multiple_proteins.fasta",
    "codon_usage_freq_table_human.csv",
    "codon_usage_freq_table_yeast.csv",
    "coding_wheel.txt",
]


@pytest.mark.parametrize("name", EXPECTED_FILES)
def test_promised_file_exists_and_is_non_empty(name):
    path = DATA / name
    assert path.is_file(), f"missing {path}"
    assert path.stat().st_size > 0


def test_single_protein_is_mndteai():
    assert (DATA / "single_protein.txt").read_text().strip() == "MNDTEAI"


def _fasta_records(path):
    ids = []
    for line in path.read_text().splitlines():
        if line.startswith(">"):
            ids.append(line[1:].strip())
    return ids


def test_small_proteins_has_two_records():
    assert len(_fasta_records(DATA / "small_proteins.fasta")) == 2


def test_test_sequences_match_documented_ids():
    text = (DATA / "test_sequences.fasta").read_text()
    assert "MPNTLACP" in text
    assert "MLDQVNKLKYPEVSLT" in text


def test_multiple_proteins_has_at_least_five_and_a_spike_fragment():
    ids = _fasta_records(DATA / "multiple_proteins.fasta")
    assert len(ids) >= 5
    assert any("spike" in i.lower() or "sars" in i.lower() for i in ids)


@pytest.mark.parametrize("name", ["codon_usage_freq_table_human.csv", "codon_usage_freq_table_yeast.csv"])
def test_codon_tables_have_codon_rows(name):
    rows = []
    for line in (DATA / name).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p for p in line.split(",") if p != ""]
        if parts:
            rows.append(parts)
    assert len(rows) >= 60
    assert all(len(p) >= 2 for p in rows)
