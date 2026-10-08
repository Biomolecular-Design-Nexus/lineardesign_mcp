"""Tool payloads must be JSON-stable: no Python sets leaking into metadata (BUG-AD).

Every script embeds its merged config in metadata.config; valid_amino_acids is a
set, which FastMCP stringifies with a process-dependent iteration order, so the
same call returned a different payload each run.
"""
import json
import sys
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
FASTA = str(ROOT / "examples/data/small_proteins.fasta")


def _assert_json_stable(payload, label):
    text = json.dumps(payload)  # raises TypeError on a raw set
    assert "set(" not in text
    # a stringified set would still contain "{'" — reject that too
    cfg = payload.get("metadata", {}).get("config", {})
    value = cfg.get("valid_amino_acids")
    if value is not None:
        assert isinstance(value, (list, str)), f"{label}: {type(value).__name__}"
        if isinstance(value, str):
            assert not value.startswith("{'"), f"{label}: stringified set leaked"
    return text


def test_batch_payload_is_json_safe_and_stable():
    payload = server.batch_process_small(input_data=FASTA, output_format="json")
    _assert_json_stable(payload, "batch")
    a = server.batch_process_small(input_data=FASTA, output_format="json")
    assert json.dumps(payload["metadata"]["config"], sort_keys=True) == \
           json.dumps(a["metadata"]["config"], sort_keys=True)


def test_single_payload_is_json_safe():
    _assert_json_stable(server.optimize_single_sequence(input_data="MNDTEAI"), "single")


def test_lambda_payload_is_json_safe():
    _assert_json_stable(server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_value=1.0), "lambda")


def test_codon_payload_is_json_safe():
    _assert_json_stable(server.optimize_codon_usage(input_data="MNDTEAI", organism="human"), "codon")
