"""Documented launch/inspect commands must work with FastMCP 4.x (BUG-M)."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _fastmcp_cli():
    return str(Path(sys.executable).with_name("fastmcp"))


def test_fastmcp_inspect_lists_all_tools():
    proc = subprocess.run(
        [_fastmcp_cli(), "inspect", "src/server.py"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-800:]
    assert "Tools:" in proc.stdout
    assert "16" in proc.stdout


def test_docs_use_a_valid_fastmcp_command():
    # 'fastmcp dev src/server.py' (no subcommand) is a 3.x idiom that fails on 4.x.
    bad = re.compile(r"fastmcp dev src/server\.py")
    for doc in ["README.md", "reports/IMPLEMENTATION_SUMMARY.md", "reports/step6_mcp_tools.md"]:
        assert not bad.search((ROOT / doc).read_text()), f"{doc} still teaches the 3.x form"


def test_docs_do_not_reference_the_removed_anthropic_inspector_package():
    for doc in ["README.md", "reports/step6_mcp_tools.md"]:
        assert "@anthropic/mcp-inspector" not in (ROOT / doc).read_text(), doc


def test_documented_tool_listing_api_exists():
    import asyncio

    import server  # noqa: E402 - path prepared by conftest

    tools = asyncio.run(server.mcp.list_tools())
    assert len(tools) == 16
    readme = (ROOT / "README.md").read_text()
    assert "mcp.get_tools()" not in readme, "README still uses the removed FastMCP 3.x get_tools()"
    assert "mcp.list_tools()" in readme
