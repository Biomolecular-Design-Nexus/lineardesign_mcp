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


def test_features_sync_claim_is_length_qualified():
    """300 aa takes ~68 s end-to-end, so a blanket "<30s" claim is wrong."""
    readme = (ROOT / "README.md").read_text()
    features = readme.split("## Features", 1)[1].split("## Quick Start", 1)[0]
    sync_lines = [ln for ln in features.splitlines() if "Sync Tools" in ln]
    assert sync_lines, "no Sync Tools bullet in Features"
    bullet = sync_lines[0].lower()
    assert "aa" in bullet or "length" in bullet or "short" in bullet, (
        f"Sync Tools claim is not length-qualified: {sync_lines[0]}"
    )


def test_length_limit_section_gives_the_300aa_cost():
    section = (ROOT / "README.md").read_text().split("### Sequence Length Limit", 1)[1]
    head = section.split("###", 1)[0]
    assert "300 aa" in head and "s" in head
    assert ("67" in head) or ("68" in head) or ("minute" in head.lower())


def test_examples_readme_only_references_processable_inputs():
    """BUG-BE/BF: examples/README.md also pointed UC-003/UC-004 at the spike."""
    text = (ROOT / "examples" / "README.md").read_text()
    referenced = set(re.findall(r"examples/data/([A-Za-z0-9_.-]+)", text))
    lengths = _fasta_max_lengths()
    too_long = {n: lengths.get(n) for n in referenced
                if n.endswith(".fasta") and lengths.get(n, 0) > PRACTICAL_LIMIT}
    assert not too_long, f"examples/README.md uses unprocessable inputs: {too_long}"


def test_long_proteins_are_routed_to_the_submit_api():
    """BUG-BO: 200+ aa takes tens of seconds, so it belongs under Submit API."""
    readme = (ROOT / "README.md").read_text()
    sync = readme.split("### When to Use Sync API", 1)[1].split("### ", 1)[0]
    submit = readme.split("### When to Use Submit API", 1)[1].split("### ", 1)[0]
    assert "Full-length" not in sync, "long proteins listed as a sync-API use case"
    assert "Full-length" in submit
