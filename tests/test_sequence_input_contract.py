"""input_data must accept comma-separated sequences, as documented (BUG-V).

The tool docstrings and the README say input_data is a "FASTA file path or
comma-separated sequences", but only a path/single sequence worked: a comma
string raised for lambda/codon/batch, and the `sequences=` alternative could
not be used because input_data was still required.
"""
import sys
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
FASTA = str(ROOT / "examples/data/test_sequences.fasta")
COMMA = "MNDTEAI,MLDQVNKLKYPEVSLT"


def test_lambda_accepts_comma_separated_input_data():
    assert server.optimize_lambda_tuning(input_data=COMMA, lambda_value=1.0)["status"] == "success"


def test_codon_accepts_comma_separated_input_data():
    assert server.optimize_codon_usage(input_data=COMMA, organism="human")["status"] == "success"


def test_batch_accepts_comma_separated_input_data():
    assert server.batch_process_small(input_data=COMMA, output_format="json")["status"] == "success"


def test_file_paths_and_single_sequences_still_work():
    assert server.optimize_lambda_tuning(input_data=FASTA, lambda_value=1.0)["status"] == "success"
    assert server.optimize_codon_usage(input_data="MNDTEAI", organism="human")["status"] == "success"
