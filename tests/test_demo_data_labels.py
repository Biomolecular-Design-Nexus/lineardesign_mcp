"""Every Demo Data row must describe the file's real use (BUG-BB).

coding_wheel.txt was labelled "Internal use", but nothing in this repository
reads examples/data/coding_wheel.txt -- the upstream binary loads
repo/LinearDesign/coding_wheel.txt. Files with no code reference must say so.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTE_WORDS = ("reference", "not read", "manual", "parsing", "exceeds", "only")


def _demo_rows():
    readme = (ROOT / "README.md").read_text()
    section = readme.split("## Demo Data", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\|\s*`([^`]+)`\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", section, re.M)
    return {name.strip(): (desc.strip(), use.strip()) for name, desc, _size, use in rows}


def _has_code_reference(name):
    out = subprocess.run(
        ["git", "grep", "-ln", name, "--", "src", "scripts", "examples", "configs",
         ":(exclude)*.md"],
        cwd=str(ROOT), capture_output=True, text=True,
    ).stdout.strip()
    return bool(out)


def test_unreferenced_demo_files_are_labelled_as_such():
    unreferenced = []
    for name, (_desc, use) in _demo_rows().items():
        if not _has_code_reference(name):
            if not any(word in use.lower() for word in NOTE_WORDS):
                unreferenced.append((name, use))
    assert not unreferenced, f"demo files claim a use nothing performs: {unreferenced}"


def test_documented_results_csv_output_is_ignored():
    """examples/README.md writes results.csv at the repo root; it must not
    dirty the working tree (BUG-BG)."""
    import subprocess
    proc = subprocess.run(["git", "check-ignore", "-q", "results.csv"], cwd=str(ROOT))
    assert proc.returncode == 0, "results.csv is not gitignored"
