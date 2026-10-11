"""The @-reference table must only point at paths a clone actually has (BUG-AJ).

`@results/` was listed as "Reference output directory", but results/ is
gitignored, so a fresh clone has no such directory.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _rows():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("**Using @ References", 1)[1].split("## ", 1)[0]
    return [line for line in section.splitlines() if line.strip().startswith("|") and "`" in line]


def _is_ignored(path):
    proc = subprocess.run(["git", "check-ignore", "-q", path], cwd=str(ROOT))
    return proc.returncode == 0


def test_at_references_are_tracked_or_annotated_as_generated():
    problems = []
    for row in _rows():
        ref = re.search(r"`@([^`]+)`|`([^`]+)`", row)
        if not ref:
            continue
        path = (ref.group(1) or ref.group(2)).rstrip("/")
        if _is_ignored(path):
            lowered = row.lower()
            if "created on" not in lowered and "generated" not in lowered:
                problems.append(row.strip())
    assert not problems, f"@-references point at untracked paths without a note: {problems}"
