"""The repo must declare its runtime deps and document the python2 toolchain (BUG-G).

README claimed the dependencies were "pre-installed" and named loguru, but
there was no requirements.txt/pyproject and the upstream python2 + gflags +
six + C++ toolchain were never mentioned.
"""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STDLIB = set(sys.stdlib_module_names) | {"__future__"}


def _top_level_imports(path: Path):
    names = set()
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_requirements_file_exists_and_declares_fastmcp():
    req = ROOT / "requirements.txt"
    assert req.is_file(), "requirements.txt is missing"
    text = req.read_text().lower()
    assert "fastmcp" in text


def test_every_third_party_import_is_declared():
    local = {"server", "utils", "jobs", "single_optimization", "lambda_optimization",
             "codon_usage_optimization", "batch_processing", "lib", "io"}
    declared = (ROOT / "requirements.txt").read_text()
    third_party = set()
    for path in list((ROOT / "src").rglob("*.py")) + list((ROOT / "scripts").rglob("*.py")):
        third_party |= _top_level_imports(path) - STDLIB - local
    third_party = {n for n in third_party if not n.startswith("_")}
    assert third_party, "expected at least fastmcp to be detected"
    for name in third_party:
        package = {"fastmcp": "fastmcp"}.get(name, name)
        assert package in declared.lower(), f"{name} imported but not in requirements.txt"


def test_readme_documents_the_python2_toolchain():
    readme = (ROOT / "README.md").read_text().lower()
    assert "python 2" in readme or "python2" in readme
    assert "gflags" in readme
