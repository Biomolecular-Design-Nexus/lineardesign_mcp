"""README's testing commands must point at files that exist (BUG-D)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCUMENTED = [
    "python tests/direct_tool_tests.py",
    "python tests/run_integration_tests.py",
]


def test_readme_test_commands_target_existing_files():
    readme = (ROOT / "README.md").read_text()
    for command in DOCUMENTED:
        assert command in readme, f"README no longer documents: {command}"
        script = ROOT / command.split()[1]
        assert script.is_file(), f"README documents a missing file: {script}"
