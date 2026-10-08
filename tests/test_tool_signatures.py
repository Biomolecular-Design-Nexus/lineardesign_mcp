"""The README's optimize_single_sequence prompt must match the real signature (BUG-E).

The tool signature is ``optimize_single_sequence(input_data, protein=None, ...)``:
``input_data`` is the required argument, ``protein`` is optional. The README
used to tell users to call it with ``protein=`` only, which raises TypeError.
"""
import re
from pathlib import Path

import pytest

import server

ROOT = Path(__file__).resolve().parent.parent


def test_documented_input_data_call_works_end_to_end():
    result = server.optimize_single_sequence(input_data="MNDTEAI", verbose=False)
    assert result["status"] == "success"
    assert result["result"]["mrna_sequence"] == "AUGAACGAUACGGAGGCGAUC"


def test_protein_only_call_is_rejected_as_the_docs_once_suggested():
    with pytest.raises(TypeError):
        server.optimize_single_sequence(protein="MNDTEAI", verbose=True)


@pytest.mark.parametrize("doc", ["README.md", "reports/step6_mcp_tools.md", "reports/step7_integration.md"])
def test_no_doc_still_teaches_the_protein_only_prompt(doc):
    text = (ROOT / doc).read_text()
    assert not re.search(r"optimize_single_sequence with protein", text)
