"""Shipped reports must not contradict current behaviour (BUG-AF).

README's Support section points at reports/step6_mcp_tools.md as the API
documentation, so that file has to match the implementation. The remaining
reports are historical snapshots and must say so and point at the current
docs.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
API_DOC = REPORTS / "step6_mcp_tools.md"

STALE_IN_API_DOC = [
    r"0\.003s", r"0\.045s", r"0\.05s/seq", r"0\.046s", r"21\.65",
    r'"mRNA"', r'"MFE"', r'"CAI"',
    r"error_type", r'"progress":\s*45', r"Any size, instant results",
    r"fastmcp, loguru",
]
HISTORICAL = [
    "IMPLEMENTATION_SUMMARY.md",
    "INTEGRATION_COMPLETE.md",
    "step4_execution.md",
    "step5_scripts.md",
]


def test_api_doc_has_no_stale_claims():
    text = API_DOC.read_text()
    hits = [pattern for pattern in STALE_IN_API_DOC if re.search(pattern, text)]
    assert not hits, f"step6_mcp_tools.md still contains {hits}"


def test_historical_reports_point_at_the_current_docs():
    for name in HISTORICAL:
        head = (REPORTS / name).read_text()[:700].lower()
        assert "readme.md" in head, f"{name} does not point at README.md"
        assert "historical" in head or "superseded" in head, (
            f"{name} is not marked as a historical snapshot"
        )


def test_api_doc_organism_example_matches_the_implementation():
    """BUG-AP: step6 listed 3 organisms; the tool returns 4 + available_tables."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    import server

    real = server.get_supported_organisms()
    text = API_DOC.read_text()
    for code in real["supported_organisms"]:
        assert f'"{code}"' in text, f"{code} missing from the API doc example"
    assert f'"total": {len(real["supported_organisms"])}' in text


def _tracked_reports():
    import subprocess
    out = subprocess.run(["git", "ls-files", "reports/"], cwd=str(ROOT),
                         capture_output=True, text=True).stdout.split()
    return [ROOT / name for name in out if name.endswith((".md", ".json"))]


def test_every_tracked_report_is_marked_historical():
    """BUG-AS: only 4 of the reports carried the historical marker."""
    missing = []
    for path in _tracked_reports():
        if path.name == "step6_mcp_tools.md":  # the current API doc
            continue
        if "historical snapshot" not in path.read_text():
            missing.append(str(path.relative_to(ROOT)))
    assert not missing, f"unmarked reports: {missing}"


def test_api_doc_has_no_blanket_under_30s_claim():
    """BUG-AZ: a 300 aa sequence takes ~68 s, so "<30 s" must be qualified."""
    text = API_DOC.read_text()
    assert "<30s" not in text and "< 30 seconds" not in text and "<30 seconds" not in text
    assert "Sequence Length Limit" in text or "length" in text.lower()


def test_api_doc_parameter_tables_match_the_tool_signatures():
    """BUG-BK: step6 documented an `organisms` param removed in BUG-Q."""
    import inspect
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    import server

    text = API_DOC.read_text()
    problems = []
    for section in __import__("re").split(r"\n#### ", text)[1:]:
        name = section.split("\n", 1)[0].strip()
        if not hasattr(server, name):
            continue
        block = __import__("re").search(r"\*\*Parameters:\*\*.*?\n((?:\|.*\n)+)", section)
        documented = set()
        if block:
            for line in block.group(1).splitlines():
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if cells and cells[0] not in ("Name", "") and not set(cells[0]) <= set("- "):
                    documented.add(cells[0])
        real = set(inspect.signature(getattr(server, name)).parameters)
        if documented != real:
            problems.append((name, sorted(real - documented), sorted(documented - real)))
    assert not problems, f"step6 parameter tables drifted: {problems}"


def test_all_json_blocks_in_the_docs_parse():
    """BUG-BM: step6's batch_process_small example used `[...]`, which is not JSON."""
    import json
    for doc in ["README.md", "reports/step6_mcp_tools.md"]:
        text = (ROOT / doc).read_text()
        for i, block in enumerate(re.findall(r"```json\s*(.*?)\s*```", text, re.S)):
            try:
                json.loads(block)
            except Exception as exc:  # noqa: BLE001 - report every bad block
                raise AssertionError(f"{doc}: json block {i} does not parse: {exc}") from exc


def test_api_doc_does_not_claim_log_streaming():
    """BUG-BV: logs are fetched on demand (tail of job.log), not streamed."""
    text = API_DOC.read_text().lower()
    assert "log streaming" not in text
    assert "real-time" not in text


def test_api_doc_structure_lists_only_existing_files():
    """BUG-BV: the Architecture tree listed a non-existent src/jobs/store.py."""
    import re
    tree = API_DOC.read_text().split("### MCP Server Structure", 1)[1].split("```", 2)[1]
    missing = [name for name in re.findall(r"([A-Za-z0-9_]+\.py)", tree)
               if not list(ROOT.rglob(name))]
    assert not missing, f"structure tree lists non-existent files: {missing}"


def test_readme_features_do_not_claim_log_streaming():
    features = (ROOT / "README.md").read_text().split("## Features", 1)[1].split("## Quick Start", 1)[0]
    assert "log streaming" not in features.lower()


def test_api_doc_python_commands_reference_existing_files():
    """BUG-BZ: step6 documented `python test_mcp.py`, but it lives in tests/."""
    import re
    text = API_DOC.read_text()
    problems = []
    for script in re.findall(r"python\s+([A-Za-z0-9_./-]+\.py)", text):
        if script.startswith("-"):
            continue
        if not (ROOT / script).exists():
            problems.append(script)
    assert not problems, f"step6 documents missing scripts: {problems}"


def test_api_doc_job_lifecycle_covers_every_status():
    """BUG-CE: the Job Lifecycle block listed only pending/running/completed,
    omitting the observable failed and cancelled terminal states."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from jobs.manager import JobStatus

    block = API_DOC.read_text().split("### Job Lifecycle", 1)[1].split("```", 2)[1]
    missing = [s.value for s in JobStatus if s.value not in block]
    assert not missing, f"lifecycle omits {missing}"


def test_api_doc_uses_real_fastmcp_subcommands():
    """BUG-CG: step6 documented `fastmcp tools ...`, which does not exist."""
    import re
    import subprocess
    import sys

    cli = str(Path(sys.executable).with_name("fastmcp"))
    help_text = subprocess.run([cli, "--help"], capture_output=True, text=True, timeout=60).stdout
    # the help is a rich table: lines look like "│ inspect   ... │"
    available = set(re.findall(r"[|│]\s*([a-z][a-z-]+)\s{2,}", help_text))
    assert "inspect" in available, "could not read the fastmcp subcommand list"
    documented = set(re.findall(r"fastmcp ([a-z][a-z-]+)", API_DOC.read_text()))
    unknown = documented - available
    assert not unknown, f"step6 uses unknown fastmcp subcommands: {unknown}"


def _live_payloads():
    import tempfile

    import server

    return {
        "optimize_single_sequence": server.optimize_single_sequence(input_data="MNDTEAI"),
        "optimize_lambda_tuning": server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_value=1.0),
        "optimize_codon_usage": server.optimize_codon_usage(input_data="MNDTEAI", organism="yeast"),
        "batch_process_small": server.batch_process_small(
            input_data="examples/data/small_proteins.fasta", output_format="json"
        ),
        "validate_protein_sequence": server.validate_protein_sequence("MNDTEAI"),
        "get_supported_organisms": server.get_supported_organisms(),
        "get_example_data": server.get_example_data(),
        "submit_lambda_optimization": server.submit_lambda_optimization(
            input_data="MNDTEAI", lambda_range=[0, 1, 1], output_dir=tempfile.mkdtemp()
        ),
    }


def _keys(obj):
    if isinstance(obj, dict):
        return set(obj)
    if isinstance(obj, list) and obj:
        return _keys(obj[0])
    return set()


def _doc_only_keys(doc_obj, live_obj, path=""):
    out = [f"{path}{k}" for k in _keys(doc_obj) - _keys(live_obj)]
    if isinstance(doc_obj, dict) and isinstance(live_obj, dict):
        for k in set(doc_obj) & set(live_obj):
            out += _doc_only_keys(doc_obj[k], live_obj[k], f"{path}{k}.")
    return sorted(out)


def test_api_doc_return_examples_have_no_phantom_keys():
    """BUG-DA: the single/codon return examples showed legacy keys
    (`result.structure`, `result.protein`, `metadata.runtime`,
    `results.sequence`, `results.optimized_codons`) that the tools never emit.
    """
    import json
    import re

    text = API_DOC.read_text()
    problems = {}
    for name, live in _live_payloads().items():
        section = text.split(f"#### {name}", 1)[-1]
        block = re.search(r"```json\s*(.*?)\s*```", section, re.S)
        if not block:
            continue
        doc_obj = json.loads(block.group(1))
        phantom = _doc_only_keys(doc_obj, live)
        if phantom:
            problems[name] = phantom
    assert not problems, f"step6 shows keys the tools never return: {problems}"
