"""A stdio MCP server must keep stdout clean: JSON-RPC only (BUG-O).

src/server.py printed a startup banner to stdout before mcp.run(), which the
client had to skip as an unparsable JSON-RPC line.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_startup_banner_goes_to_stderr_not_stdout():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "src" / "server.py")],
        cwd=str(ROOT), stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=60,
    )
    assert "Starting LinearDesign MCP Server" not in proc.stdout, proc.stdout
    assert "Starting LinearDesign MCP Server" in proc.stderr, proc.stderr
