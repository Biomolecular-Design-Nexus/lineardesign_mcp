#!/usr/bin/env python3
"""Fail-loud MCP stdio check (R11).

Launches src/server.py over stdio with the project interpreter, performs the
MCP initialize + tools/list handshake, asserts the exact tool surface, then
exercises the transport end-to-end:

* a synchronous tools/call (get_supported_organisms) and
* the asynchronous submit -> poll -> result round-trip for
  submit_batch_processing: the job must reach the terminal status
  ``completed`` and leave a real artifact on disk.

Exits non-zero on any failure. `claude mcp list` has been observed to report a
false "Connected", so prefer this check when registering the server.
"""
import asyncio
import json
import sys
import tempfile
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
TERMINAL = {"completed", "failed", "cancelled"}


async def _call(session, name, args):
    result = await session.call_tool(name, args)
    if getattr(result, "is_error", False):
        raise AssertionError(f"{name} returned an error result: {result.content}")
    text = result.content[0].text if result.content else ""
    return json.loads(text)


async def _check_transport(session) -> int:
    """One sync tools/call, then the async submit -> poll -> result flow."""
    orgs = await _call(session, "get_supported_organisms", {})
    if orgs.get("status") != "success" or not orgs.get("available_tables"):
        print(f"FAIL: get_supported_organisms payload: {orgs}")
        return 1
    print("tools/call ok: get_supported_organisms")

    out_dir = Path(tempfile.mkdtemp(prefix="ld_mcp_check_"))
    submitted = await _call(session, "submit_batch_processing", {
        "input_data": "examples/data/small_proteins.fasta",
        "output_format": "json",
        "output_dir": str(out_dir),
    })
    job_id = submitted.get("job_id")
    if submitted.get("status") != "submitted" or not job_id:
        print(f"FAIL: submit_batch_processing payload: {submitted}")
        return 1

    info = {}
    for _ in range(240):  # up to ~120 s
        info = await _call(session, "get_job_status", {"job_id": job_id})
        if info.get("status") in TERMINAL:
            break
        await asyncio.sleep(0.5)
    if info.get("status") != "completed":
        print(f"FAIL: job {job_id} did not complete: {info}")
        return 1

    results = await _call(session, "get_job_result", {"job_id": job_id})
    if results.get("status") != "success":
        print(f"FAIL: get_job_result payload: {results}")
        return 1

    artifacts = sorted(p.name for p in out_dir.glob("*") if p.is_file())
    if not artifacts:
        print(f"FAIL: job {job_id} produced no artifact in {out_dir}")
        return 1
    print(f"async round-trip ok: job={job_id} artifact={artifacts[0]}")
    return 0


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
            rc = await _check_transport(session)
            if rc:
                return rc

    print("MCP HANDSHAKE CHECK PASSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(_run()))
    except Exception as exc:  # noqa: BLE001 - surface any transport/import error
        print(f"HANDSHAKE FAILED: {type(exc).__name__}: {exc}")
        sys.exit(1)
