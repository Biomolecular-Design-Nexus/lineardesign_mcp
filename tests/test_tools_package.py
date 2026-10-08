"""src/tools is a documented namespace placeholder, not dead code (BUG-H)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_tools_package_is_importable_and_documented():
    import tools  # src/ is on sys.path via conftest

    assert tools.__doc__ and "placeholder" in tools.__doc__.lower()


def test_readme_structure_block_lists_the_tools_package():
    readme = (ROOT / "README.md").read_text()
    assert "tools/" in readme
    assert (ROOT / "src" / "tools" / "__init__.py").is_file()
