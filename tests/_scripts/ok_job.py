#!/usr/bin/env python3
"""Fixture job: writes a JSON payload into --output-dir and prints a marker."""
import argparse, json, sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--output-dir")
p.add_argument("--output")
p.add_argument("--input")
p.add_argument("--lambda-range", nargs=3)
a = p.parse_args()

target_dir = Path(a.output_dir) if a.output_dir else Path(".")
target_dir.mkdir(parents=True, exist_ok=True)
(target_dir / "result.json").write_text(json.dumps({"success": True, "argv": sys.argv[1:]}))
print("OK_JOB_DONE input=%s" % a.input)
