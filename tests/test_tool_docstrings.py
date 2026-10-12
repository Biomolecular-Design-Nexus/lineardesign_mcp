"""Every @mcp.tool() docstring's Args block must match its signature.

Systematic C-line check over src/server.py: a documented argument that is not
in the signature (or vice versa) misleads MCP clients about the tool schema.
"""
import ast
import inspect
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402

TOOL_PREFIXES = ("optimize_", "batch_", "submit_", "get_", "validate_", "cancel_", "list_")


def _tool_nodes():
    tree = ast.parse((ROOT / "src" / "server.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith(TOOL_PREFIXES):
            yield node


def test_docstring_args_match_signatures():
    problems = []
    for node in _tool_nodes():
        doc = ast.get_docstring(node) or ""
        block = re.search(r"Args:\n(.*?)(?:\n\s*Returns:|\Z)", doc, re.S)
        documented = set(re.findall(r"^\s+([a-z_]+):", block.group(1), re.M)) if block else set()
        real = set(inspect.signature(getattr(server, node.name)).parameters)
        if documented != real:
            problems.append((node.name, sorted(real - documented), sorted(documented - real)))
    assert not problems, f"docstring/signature mismatch: {problems}"


def test_there_are_sixteen_tools_documented():
    assert len(list(_tool_nodes())) == 16


def test_module_docstring_lists_every_tool():
    """BUG-DL: the module header's "Available Tools" list carried only 12 of
    the 16 registered tools."""
    module_doc = ast.get_docstring(ast.parse((ROOT / "src" / "server.py").read_text())) or ""
    missing = [node.name for node in _tool_nodes() if node.name not in module_doc]
    assert not missing, f"module docstring omits tools: {missing}"
