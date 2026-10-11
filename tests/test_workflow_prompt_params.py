"""Workflow prompts naming a tool must supply its required input_data (BUG-V/W).

Examples 2 and 3 used the optional alternatives (sequences= / protein=)
without input_data, which is the required first argument -- the same failure
mode as BUG-E.
"""
import inspect
import re
from pathlib import Path

import server

ROOT = Path(__file__).resolve().parent.parent
REQUIRES_INPUT = {
    "optimize_single_sequence", "optimize_lambda_tuning", "optimize_codon_usage",
    "batch_process_small", "submit_lambda_optimization", "submit_codon_optimization",
    "submit_batch_processing", "submit_comprehensive_analysis",
}
PROMPT_RE = re.compile(r"^\"?Use ([a-z_]+) with (.+?)\"?$", re.M)


def _prompts():
    readme = (ROOT / "README.md").read_text()
    prompts = readme.split("## Workflow Examples", 1)[1].split("## Supported Organisms", 1)[0]
    return PROMPT_RE.findall(prompts)


def test_every_listed_tool_really_exists():
    for tool, _ in _prompts():
        assert hasattr(server, tool), f"README prompt names unknown tool {tool}"


def test_prompts_that_need_input_data_supply_it():
    missing = [(t, params) for t, params in _prompts()
               if t in REQUIRES_INPUT and "input_data" not in params]
    assert not missing, f"prompts omit the required input_data: {missing}"


def test_prompts_only_name_real_parameters():
    bad = []
    for tool, params in _prompts():
        sig = inspect.signature(getattr(server, tool))
        for name in re.findall(r"([a-z_]+)\s*=", params):
            if name not in sig.parameters:
                bad.append((tool, name))
    assert not bad, f"prompts use unknown parameters: {bad}"


def _example_test_prompts():
    readme = (ROOT / "README.md").read_text()
    block = readme.split("**Example Test Prompts:**", 1)[1].split("```", 2)[1]
    return [line for line in block.splitlines() if line.strip().startswith('"')]


def test_example_test_prompts_reference_real_tools_and_params():
    tools = [name for name in REQUIRES_INPUT] + [
        "get_job_status", "get_job_result", "get_job_log", "cancel_job", "list_jobs",
        "validate_protein_sequence", "get_supported_organisms", "get_example_data",
    ]
    problems = []
    for prompt in _example_test_prompts():
        named = [t for t in tools if t in prompt]
        for tool in named:
            sig = inspect.signature(getattr(server, tool))
            for param in re.findall(r"([a-z_]+)\s*=", prompt):
                if param not in sig.parameters:
                    problems.append((prompt.strip(), tool, param))
    assert not problems, f"example prompts use unknown parameters: {problems}"


def test_test_prompts_md_uses_the_required_input_data():
    """BUG-AO: the merged tests/test_prompts.md used protein=/sequences= only."""
    text = (ROOT / "tests" / "test_prompts.md").read_text()
    for bad in ("optimize_single_sequence with protein=",
                "optimize_lambda_tuning with sequences=",
                "optimize_codon_usage with protein="):
        assert bad not in text, f"test_prompts.md still uses: {bad}"


def test_test_prompts_md_does_not_use_removed_parameters():
    """BUG-BQ: Prompt 19 passed `organisms` to submit_comprehensive_analysis,
    which no longer accepts it (removed in BUG-Q)."""
    text = (ROOT / "tests" / "test_prompts.md").read_text()
    block = text.split("### Prompt 19", 1)[1].split("###", 1)[0]
    assert "organisms" not in block, "Prompt 19 still passes organisms"
