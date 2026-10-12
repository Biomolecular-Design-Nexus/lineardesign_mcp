"""Project-local .gitignore rules must be root-anchored (BUG-B, BUG-CS).

BUG-B anchored data/ and jobs/, but left results/ and repo/ bare, so ANY
nested directory named results/ or repo/ (e.g. src/results/) is silently
ignored -- the same class of bug that once hid src/jobs/ and examples/data/.
A bare rule makes `git add` skip a real source file without any warning.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (rule, path that MUST stay ignored, nested path that MUST NOT be ignored)
CASES = [
    ("data/", "data/probe.txt", "src/data/probe.txt"),
    ("results/", "results/probe.txt", "src/results/probe.txt"),
    ("repo/", "repo/probe.txt", "src/repo/probe.txt"),
    ("jobs/", "jobs/probe.txt", "src/jobs/probe.txt"),  # src/jobs/ is real source
]


def _ignored(rel):
    proc = subprocess.run(
        ["git", "check-ignore", "-q", rel], cwd=str(ROOT),
        capture_output=True, text=True,
    )
    assert proc.returncode in (0, 1), proc.stderr
    return proc.returncode == 0


def test_root_output_dirs_are_still_ignored():
    for rule, root, _nested in CASES:
        assert _ignored(root), f"rule {rule!r} no longer ignores the root {root!r}"


def test_nested_dirs_are_not_swallowed():
    for rule, _root, nested in CASES:
        assert not _ignored(nested), f"bare {rule!r} still swallows {nested!r}"
