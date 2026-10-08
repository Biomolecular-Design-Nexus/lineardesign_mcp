#!/usr/bin/env python3
"""Integration aggregator for lineardesign_mcp.

Runs (1) the pytest suite, (2) the stdio MCP handshake check and (3) the
direct in-process tool tests, then prints a headline that distinguishes
"ran" from "succeeded". Exits non-zero unless every step passed (R17).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable

STEPS = [
    ("pytest suite", [PY, "-m", "pytest", "tests/", "-q"]),
    ("mcp handshake check", [PY, str(ROOT / "tests" / "mcp_handshake_check.py")]),
    ("direct tool tests", [PY, str(ROOT / "tests" / "direct_tool_tests.py")]),
]


def main():
    results = []
    for name, cmd in STEPS:
        print(f"\n===== {name} =====")
        proc = subprocess.run(cmd, cwd=str(ROOT))
        results.append((name, proc.returncode))
        print(f"----- {name}: exit {proc.returncode} -----")

    passed = [n for n, rc in results if rc == 0]
    failed = [n for n, rc in results if rc != 0]
    print("\n================ SUMMARY ================")
    for name, rc in results:
        print(f"  {'PASS' if rc == 0 else 'FAIL'}  {name} (exit {rc})")

    if not failed:
        headline = f"✅ ALL {len(results)} STEPS PASSED"
    elif passed:
        headline = f"⚠️ PARTIAL FAILURE: {len(passed)}/{len(results)} passed; failed: {', '.join(failed)}"
    else:
        headline = f"❌ ALL {len(results)} STEPS FAILED"
    print(headline)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
