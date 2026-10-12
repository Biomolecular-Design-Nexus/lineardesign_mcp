"""The codon script's declared organisms must match its bundled tables (BUG-CU).

scripts/codon_usage_optimization.py's DEFAULT_CONFIG advertised
supported_organisms ["human","yeast","ecoli"], but codon_table_map ships only
human and yeast (the CLI's --organism choices are {human, yeast}), so the
payload's metadata.config over-promised an unusable organism -- the same class
as BUG-Z/BUG-BL. The shipped list must equal the bundled tables.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))


def _script_config():
    import importlib

    mod = importlib.import_module("codon_usage_optimization")
    return mod.DEFAULT_CONFIG


def test_declared_organisms_equal_the_bundled_tables():
    cfg = _script_config()
    declared = list(cfg["supported_organisms"])
    bundled = list(cfg["codon_table_map"].keys())
    assert sorted(declared) == sorted(bundled), (
        f"supported_organisms {declared} != bundled tables {bundled}"
    )


def test_declared_organisms_match_the_server_available_tables():
    import server

    declared = set(_script_config()["supported_organisms"])
    available = set(server.get_supported_organisms()["available_tables"])
    assert declared == available, f"{declared} != server available_tables {available}"


def test_codon_tool_docstrings_do_not_advertise_unbundled_organisms():
    import re

    import server

    available = set(server.get_supported_organisms()["available_tables"])
    known = ("human", "yeast", "ecoli", "mouse")
    pattern = re.compile(r"\b(" + "|".join(known) + r")\b")
    problems = []
    for tool in ("optimize_codon_usage", "submit_codon_optimization"):
        doc = getattr(server, tool).__doc__ or ""
        bad = set(pattern.findall(doc)) - available
        if bad:
            problems.append((tool, sorted(bad)))
    assert not problems, f"tool docstrings advertise unusable organisms: {problems}"


def test_shipped_config_declares_only_bundled_organisms():
    """BUG-CY: configs/../codon...json's organisms.supported listed ecoli
    while its own codon_table_map (and the script) ship only human/yeast."""
    import json

    cfg = json.loads((ROOT / "configs" / "codon_usage_optimization_config.json").read_text())
    declared = set(cfg["organisms"]["supported"])
    bundled = set(_script_config()["codon_table_map"].keys())
    assert declared == bundled, f"{declared} != bundled tables {bundled}"


def test_example_docstrings_do_not_offer_unbundled_organisms():
    """BUG-DK: use_case_3 advertised "human, yeast, E. coli, etc." although its
    --organism choices are {human, yeast}; E. coli needs --codon-table."""
    text = (ROOT / "examples" / "use_case_3_codon_usage_optimization.py").read_text()
    assert "(human, yeast, E. coli, etc.)" not in text
    assert "custom table" in text.lower() or "codon-table" in text.lower()


def test_test_prompts_do_not_use_unbundled_organisms():
    """BUG-DO: Prompt 17 asked for organisms=["human","yeast","ecoli"] -- the
    call BUG-CU proved fails with "Unsupported organism(s): ['ecoli']" -- and
    Scenario 2 asked to compare ecoli codon usage too."""
    text = (ROOT / "tests" / "test_prompts.md").read_text().lower()
    assert '"ecoli"' not in text
    assert "vs ecoli" not in text
