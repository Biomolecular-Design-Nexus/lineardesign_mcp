"""scripts/README.md's Return Format must match the real payloads (BUG-BP).

It presented the union of all keys as "a consistent dictionary", but no
function returns them all (e.g. only single returns `result`; only batch
returns `output_files`; only single's metadata carries `input_protein`).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402

LIVE = {
    "run_single_optimization": lambda: server.optimize_single_sequence(input_data="MNDTEAI"),
    "run_lambda_optimization": lambda: server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_value=1.0),
    "run_codon_usage_optimization": lambda: server.optimize_codon_usage(input_data="MNDTEAI", organism="human"),
    "run_batch_processing": lambda: server.batch_process_small(
        input_data=str(ROOT / "examples/data/small_proteins.fasta"), output_format="json"),
}


def _row_for(section, name):
    return [ln for ln in section.splitlines() if ln.startswith(f"| `{name}` |")]


def test_return_format_rows_match_reality():
    section = (ROOT / "scripts" / "README.md").read_text().split("## Return Format", 1)[1]
    section = section.split("\n## ", 1)[0]
    for name, call in LIVE.items():
        payload = call()
        row = _row_for(section, name)
        assert row, f"no Return Format row for {name}"
        universal = {"status", "formatted_output", "metadata"}
        for key in payload:
            if key in universal:
                continue
            assert f"`{key}`" in row[0], f"{name} row omits {key}"
        for key in payload.get("metadata", {}):
            assert f"`{key}`" in row[0], f"{name} row omits metadata.{key}"
