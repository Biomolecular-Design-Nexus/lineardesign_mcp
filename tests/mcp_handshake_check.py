#!/usr/bin/env python3
"""Fail-loud MCP stdio handshake check (R11).

Launches src/server.py over stdio with the project interpreter, performs the
MCP initialize + tools/list handshake and asserts the exact tool surface.
Exits non-zero on any failure. `claude mcp list` has been observed to report a
false "Connected", so prefer this check when registering the server.
"""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_TOOLS = {
    "get_job_status", "get_job_result", "get_job_log", "cancel_job", "list_jobs",
    "optimize_single_sequence", "optimize_lambda_tuning", "optimize_codon_usage",
    "batch_process_small",
    "submit_lambda_optimization", "submit_codon_optimization",
    "submit_batch_processing", "submit_comprehensive_analysis",
    "validate_protein_sequence", "get_supported_organisms", "get_example_data",
}


async def _run() -> int:
    params = StdioServerParameters(
        command=str(Path(sys.executable)),
        args=[str(ROOT / "src" / "server.py")],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()

    names = {tool.name for tool in result.tools}
    missing = EXPECTED_TOOLS - names
    extra = names - EXPECTED_TOOLS
    if missing or extra:
        print(f"FAIL: missing={sorted(missing)} unexpected={sorted(extra)}")
        return 1
    print(f"handshake ok: {len(names)} tools")
    print("MCP HANDSHAKE CHECK PASSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(_run()))
    except Exception as exc:  # noqa: BLE001 - surface any transport/import error
        print(f"HANDSHAKE FAILED: {type(exc).__name__}: {exc}")
        sys.exit(1)
