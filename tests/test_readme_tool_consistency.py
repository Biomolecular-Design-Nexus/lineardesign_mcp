"""The README tool tables must list exactly the tools the server registers."""
import asyncio
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
TABLE_ROW = re.compile(r"^\|\s*`([a-z_]+)`\s*\|", re.M)


def _registered_tools():
    return {t.name for t in asyncio.run(server.mcp.list_tools())}


def _documented_tools():
    readme = (ROOT / "README.md").read_text()
    # Only the "Available Tools" section's tables.
    section = readme.split("## Available Tools", 1)[1].split("## Workflow Examples", 1)[0]
    return set(TABLE_ROW.findall(section))


def test_readme_tool_tables_match_registered_tools():
    documented = _documented_tools()
    registered = _registered_tools()
    assert documented == registered, (
        f"missing from README: {sorted(registered - documented)}; "
        f"stale in README: {sorted(documented - registered)}"
    )
    assert len(registered) == 16
