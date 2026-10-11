"""Workflow examples must reference inputs the algorithm can process (BUG-AX).

multiple_proteins.fasta contains a 1273 aa spike that the LinearDesign binary
cannot process, so a "large batch" example pointing at it always failed.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRACTICAL_LIMIT = 400


def _fasta_max_lengths():
    lengths = {}
    for path in (ROOT / "examples" / "data").glob("*.fasta"):
        longest = 0
        current = 0
        for line in path.read_text().splitlines():
            if line.startswith(">"):
                current = 0
            else:
                current += len(line.strip())
                longest = max(longest, current)
        lengths[path.name] = longest
    return lengths


def test_workflow_examples_only_reference_processable_inputs():
    readme = (ROOT / "README.md").read_text()
    workflows = readme.split("## Workflow Examples", 1)[1].split("## Supported Organisms", 1)[0]
    referenced = set(re.findall(r"@examples/data/([A-Za-z0-9_.-]+)", workflows))
    assert referenced, "no @examples/data references found in the workflow examples"
    lengths = _fasta_max_lengths()
    too_long = {name: lengths.get(name) for name in referenced
                if name.endswith(".fasta") and lengths.get(name, 0) > PRACTICAL_LIMIT}
    assert not too_long, f"workflow examples use unprocessable inputs: {too_long}"


def test_the_length_limit_is_documented():
    readme = (ROOT / "README.md").read_text()
    assert "Sequence Length Limit" in readme
    assert "1273" in readme and "no mrna" in readme.lower()
