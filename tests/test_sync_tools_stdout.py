"""Sync tools run the scripts in-process: they must not write to stdout (BUG-AB).

The scripts print progress with print(); when src/server.py imports and calls
run_*() in-process those lines land on the MCP server's stdout, which carries
the JSON-RPC stream, so the client logged
'Failed to parse JSONRPC message ... input_value=Processing 2 sequences...'.
"""
import sys
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
FASTA = str(ROOT / "examples/data/small_proteins.fasta")
ALLOWED_STDOUT = ""  # the server's stdout must stay protocol-clean


def test_batch_process_small_writes_nothing_to_stdout(capsys):
    server.batch_process_small(input_data=FASTA, output_format="json")
    assert capsys.readouterr().out == ALLOWED_STDOUT


def test_codon_usage_writes_nothing_to_stdout(capsys):
    server.optimize_codon_usage(input_data="MNDTEAI", compare_organisms=True)
    assert capsys.readouterr().out == ALLOWED_STDOUT


def test_lambda_tuning_writes_nothing_to_stdout(capsys):
    server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_range=[0.0, 1.0, 1.0])
    assert capsys.readouterr().out == ALLOWED_STDOUT
