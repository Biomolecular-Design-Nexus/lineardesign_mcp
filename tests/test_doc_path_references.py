"""Documented file paths must exist and must not leak machine-specific roots (BUG-S)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["README.md", "scripts/README.md", "examples/README.md"]
CONFIG_RE = re.compile(r"configs/[A-Za-z0-9_./-]+\.json")


def test_documented_config_paths_exist():
    missing = []
    for doc in DOCS:
        for ref in CONFIG_RE.findall((ROOT / doc).read_text()):
            if not (ROOT / ref).is_file():
                missing.append(f"{doc}: {ref}")
    assert not missing, f"documents point at missing config files: {missing}"


def test_dev_reports_use_portable_paths():
    leaked = []
    for path in (ROOT / "reports").rglob("*.md"):
        if "/home/xux" in path.read_text():
            leaked.append(str(path.relative_to(ROOT)))
    assert not leaked, f"machine-specific home paths in: {leaked}"


def test_placeholder_paths_keep_the_documented_layout():
    """BUG-CK: a normalised placeholder must still point at the real layout."""
    leaked = []
    for path in (ROOT / "reports").rglob("*.md"):
        if "/path/to/server.py" in path.read_text():
            leaked.append(str(path.relative_to(ROOT)))
    assert not leaked, f"placeholder collapsed the project layout in: {leaked}"


def test_command_examples_have_no_bare_placeholder_tokens():
    """BUG-CT: `--input FILE --output FILE` is not a runnable example.

    Every path in a documented command must be a real repository path or an
    explicit `<placeholder>` (the convention from BUG-CN); a bare ALL-CAPS
    token like FILE/DIR looks real but does not exist, so the command fails
    with a file-not-found error if copied verbatim.
    """
    bad = re.compile(r"--(input|output|config|codon-table|directory)\s+(FILE|DIR|PATH)\b")
    hits = []
    for doc in DOCS:
        for i, line in enumerate((ROOT / doc).read_text().splitlines(), 1):
            if bad.search(line):
                hits.append(f"{doc}:{i}")
    assert not hits, f"bare placeholder token in documented commands: {hits}"
