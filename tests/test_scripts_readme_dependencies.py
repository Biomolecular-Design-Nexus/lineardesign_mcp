"""scripts/README's Dependencies list must match the real imports (BUG-DQ).

It enumerated argparse/subprocess/sys/os/csv/json/pathlib/time/datetime/
typing/statistics but the scripts also import `glob` (batch_processing) -- and
the repo-local `lib` package, which the header's "only standard library
imports" wording ignores.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTION = (ROOT / "scripts" / "README.md").read_text().split("## Dependencies", 1)[1].split("## Repo", 1)[0]


def _imported_modules():
    mods = set()
    for path in sorted((ROOT / "scripts").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                mods |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.add(node.module.split(".")[0])
    return mods - {"lib"}  # the repo-local package, documented separately


def test_every_import_is_listed():
    missing = sorted(m for m in _imported_modules() if f"`{m}`" not in SECTION)
    assert not missing, f"scripts/README Dependencies omits {missing}"


def test_header_mentions_the_repo_local_library():
    assert "lib/" in SECTION or "`lib`" in SECTION, SECTION


def test_design_principles_do_not_claim_stdlib_only():
    principles = (ROOT / "scripts" / "README.md").read_text().split("## Design Principles", 1)[1].split("## ", 1)[0]
    assert "standard library only" not in principles
    assert "lib/" in principles
