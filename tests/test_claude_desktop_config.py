"""The Claude Desktop snippet must use absolute paths (BUG-AG).

Claude Desktop starts the server from an arbitrary working directory, so the
old snippet's "./env" and "src/server.py" did not resolve (verified: running
the same command from /tmp exits 2 with 'can't open file /tmp/src/server.py').
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _config_entries():
    entries = []
    for doc in ("README.md", "reports/step6_mcp_tools.md"):
        text = (ROOT / doc).read_text()
        for block in re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S):
            if "mcpServers" not in block:
                continue
            data = json.loads(block)
            entries.append((doc, data["mcpServers"]["LinearDesign"]))
    assert entries, "no Claude Desktop mcpServers snippet found"
    return entries


def test_documented_configs_contain_no_relative_paths():
    for doc, entry in _config_entries():
        tokens = [entry["command"], *entry["args"]]
        relative = [t for t in tokens
                    if t.startswith("./") or t.startswith("../")
                    or (t.endswith(".py") and not t.startswith("/"))]
        assert not relative, f"{doc} still uses relative paths: {relative}"


def test_absolute_invocation_works_from_an_unrelated_directory(tmp_path):
    proc = subprocess.run(
        [str(ROOT / "env" / "bin" / "python"), str(ROOT / "src" / "server.py")],
        cwd="/tmp", stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode in (0, 124), proc.stderr[-400:]


def test_claude_code_add_commands_avoid_unreliable_substitutions():
    """BUG-AK: `$(which python)` is empty unless ./env is activated, and the
    command then fails with 'Command is required' (rc=1)."""
    readme = (ROOT / "README.md").read_text()
    add_lines = [ln for ln in readme.splitlines() if "claude mcp add" in ln]
    assert add_lines, "no `claude mcp add` example found"
    bad = [ln for ln in add_lines if "$(which python)" in ln or "$(pwd)" in ln]
    assert not bad, f"unreliable path substitution in: {bad}"
