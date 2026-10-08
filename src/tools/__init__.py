"""Tool namespace placeholder for the LinearDesign MCP server.

The MCP tools are declared directly in :mod:`server` with ``@mcp.tool()``;
this package is intentionally empty and kept so the ``src/tools`` namespace
exists for future grouping without changing import paths. It has no runtime
dependents (verified with ``git grep -n 'from tools\\|import tools'``).
"""
