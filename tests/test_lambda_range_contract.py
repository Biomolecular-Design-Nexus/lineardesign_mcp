"""optimize_lambda_tuning must honour lambda_range (BUG-AT).

The MCP tool always passes lambda_value (default 0.0), and the script's
_parse_lambda_values checked `lambda_value is not None` first, so a requested
lambda_range was silently ignored and only lambda=0 ran.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

import server


def test_lambda_range_is_swept_by_the_tool():
    result = server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_range=[0, 2, 1])
    assert result["status"] == "success"
    assert result["lambda_values"] == [0.0, 1.0, 2.0]
    assert len(result["results"]) == 3


def test_single_lambda_value_still_works():
    result = server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_value=3.0)
    assert result["lambda_values"] == [3.0]


def test_script_parser_prefers_an_explicit_range():
    sys.path.insert(0, str(ROOT / "scripts"))
    from lambda_optimization import _parse_lambda_values

    assert _parse_lambda_values({"lambda_value": 0.0, "lambda_range": [0, 2, 1]}, {}) == [0.0, 1.0, 2.0]
    assert _parse_lambda_values({"lambda_value": 3.0}, {}) == [3.0]


def test_results_are_a_flat_list_of_records():
    """The payload must match the sibling tools: results is a flat list."""
    result = server.optimize_lambda_tuning(
        input_data="MNDTEAI,MLDQVNKLKYPEVSLT", lambda_range=[0, 2, 1]
    )
    assert len(result["results"]) == 6  # 2 sequences x 3 lambdas
    assert all(isinstance(record, dict) for record in result["results"])
    assert sorted({record["lambda"] for record in result["results"]}) == [0, 1, 2]


def test_no_sync_tool_returns_nested_result_lists():
    """optimize_single_sequence uses a singular `result`; the list-returning
    tools must all give a flat list of records."""
    single = server.optimize_single_sequence(input_data="MNDTEAI")
    assert isinstance(single["result"], dict)

    list_tools = {
        "lambda": server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_value=1.0),
        "codon": server.optimize_codon_usage(input_data="MNDTEAI", organism="human"),
        "batch": server.batch_process_small(
            input_data="examples/data/small_proteins.fasta", output_format="json"
        ),
    }
    for name, payload in list_tools.items():
        records = payload["results"]
        assert isinstance(records, list), name
        assert records, name
        assert not any(isinstance(record, list) for record in records), (
            f"{name} still returns a list of lists"
        )
