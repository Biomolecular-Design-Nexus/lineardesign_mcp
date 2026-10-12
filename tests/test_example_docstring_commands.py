"""Example commands must use real files or explicit placeholders (BUG-CN).

use_case_3/4's docstring examples passed bare names like `proteins.fasta`
and `custom_table.csv`, which look like real files but do not exist; running
them fails. Paths that are not in the repository must be written as
`<placeholder>` (the convention used by scripts/*.py).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH_FLAGS = ("--input", "--directory", "--codon-table")


def test_example_commands_reference_real_files_or_placeholders():
    problems = []
    for script in sorted((ROOT / "examples").glob("use_case_*.py")):
        for cmd in re.findall(r"python examples/\S+\.py (.+)", script.read_text()):
            for flag in PATH_FLAGS:
                for value in re.findall(rf"{flag}\s+(\S+)", cmd):
                    if value.startswith("<"):
                        continue
                    if not (ROOT / value.rstrip("/")).exists():
                        problems.append((script.name, flag, value))
    assert not problems, f"example commands reference non-existent paths: {problems}"


def test_example_output_values_are_files_or_placeholders():
    """BUG-DC: `--output` is a FILE for the examples (they have `--output-dir`
    for directories), but use_case_4's docstring showed `--output results/`,
    which fails with IsADirectoryError."""
    problems = []
    for script in sorted((ROOT / "examples").glob("use_case_*.py")):
        for cmd in re.findall(r"python examples/\S+\.py (.+)", script.read_text()):
            for value in re.findall(r"--output\s+(\S+)", cmd):
                if value.startswith("<"):
                    continue
                if value.endswith("/"):
                    problems.append((script.name, value))
    assert not problems, f"--output given a directory (use --output-dir): {problems}"
