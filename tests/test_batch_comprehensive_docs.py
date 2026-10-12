"""--comprehensive / submit_comprehensive_analysis must be accurate (BUG-DM).

Its help said "Run every lambda in --lambda-range and save all output formats",
but a --lambda-range sweep already runs WITHOUT the flag (measured: 12 records
for 2 sequences x lambda 0..5), and `kwargs['comprehensive']` is never read --
yet scripts/README listed `comprehensive` as a run_batch_processing kwarg.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = (ROOT / "scripts" / "batch_processing.py").read_text()
README = (ROOT / "scripts" / "README.md").read_text()


def test_lambda_range_help_does_not_require_comprehensive():
    assert "used with --comprehensive" not in SCRIPT


def test_comprehensive_help_does_not_claim_the_lambda_sweep():
    assert "Run every lambda in --lambda-range" not in SCRIPT


def test_readme_does_not_advertise_the_inert_kwarg():
    assert "batch_size, comprehensive," not in README


def test_comprehensive_tool_docstring_does_not_claim_organism_work():
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    import server

    doc = server.submit_comprehensive_analysis.__doc__ or ""
    assert "Multi-organism codon optimization" not in doc
    assert "combining lambda tuning and codon optimization" not in doc


def test_workflow_docs_do_not_promise_all_strategies():
    """BUG-DP: the comprehensive workflows promised "all optimization
    strategies", though the job only sweeps lambda + batch statistics."""
    for doc in ("README.md", "reports/step6_mcp_tools.md"):
        assert "all optimization strategies" not in (ROOT / doc).read_text(), doc
