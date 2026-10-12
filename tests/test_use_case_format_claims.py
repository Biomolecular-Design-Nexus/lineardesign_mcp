"""The "Key Features by Use Case" table must match what the scripts can emit (BUG-CB).

UC-003 was credited with CSV output, but
examples/use_case_3_codon_usage_optimization.py has no --format flag and no
CSV/JSON/FASTA writer -- it only writes the formatted text.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "examples" / "README.md"
SCRIPT_FOR = {
    "UC-001": "use_case_1_single_optimization.py",
    "UC-002": "use_case_2_lambda_optimization.py",
    "UC-003": "use_case_3_codon_usage_optimization.py",
    "UC-004": "use_case_4_batch_processing.py",
}


def _rows():
    section = README.read_text().split("## Key Features by Use Case", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] in SCRIPT_FOR:
            rows[cells[0]] = cells[-1]
    return rows


def test_claimed_output_formats_have_a_writer():
    problems = []
    for uc, formats in _rows().items():
        text = (ROOT / "examples" / SCRIPT_FOR[uc]).read_text()
        checks = {
            "CSV": re.search(r"csv\.(Dict)?Writer", text),
            "JSON": "json.dump" in text,
            "FASTA": re.search(r'f\.write\(f?">', text),
        }
        for name, has_writer in checks.items():
            if name in formats and not has_writer:
                problems.append((uc, name))
    assert not problems, f"claimed but no writer: {problems}"


def test_docstrings_do_not_claim_an_unwritten_fasta_output():
    """BUG-DR: use_case_2's docstring said "FASTA format input/output support"
    although it only writes CSV or the formatted text (the README table
    already says "Text, CSV")."""
    text = (ROOT / "examples" / "use_case_2_lambda_optimization.py").read_text()
    assert "FASTA format input/output support" not in text


def test_every_claimed_output_format_has_a_writer_in_the_docstring_scripts():
    """A docstring bullet naming an output format must match a writer."""
    problems = []
    for script in sorted((ROOT / "examples").glob("use_case_*.py")):
        text = script.read_text()
        doc = text.split('"""')[1]
        for name, writer in (("FASTA", re.search(r'f\.write\(f?">', text)),
                             ("JSON", "json.dump" in text),
                             ("CSV", re.search(r"csv\.(Dict)?Writer", text))):
            if re.search(rf"{name}[^\n]*(output|format)", doc, re.I) and not writer:
                problems.append((script.name, name))
    assert not problems, f"docstring claims an unwritten format: {problems}"
