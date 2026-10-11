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
