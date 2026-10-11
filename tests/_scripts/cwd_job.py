#!/usr/bin/env python3
"""Fixture job: reports the working directory it was launched in."""
import argparse, json, os
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--output-dir")
a = p.parse_args()
target = Path(a.output_dir) if a.output_dir else Path(".")
target.mkdir(parents=True, exist_ok=True)
(target / "result.json").write_text(json.dumps({"success": True, "cwd": os.getcwd()}))
