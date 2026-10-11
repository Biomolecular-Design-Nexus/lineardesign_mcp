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
