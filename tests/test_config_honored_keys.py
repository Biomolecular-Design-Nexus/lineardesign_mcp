"""configs/*.json must say which keys the scripts actually read (BUG-BH).

The files advertised many settings (format_results, max_sequences,
parallel_processing, timeout_seconds, ...) that the scripts never consume, so
"Parameters in config files, not hardcoded" was only true for a subset.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ["single_optimization", "lambda_optimization",
           "codon_usage_optimization", "batch_processing"]
PAIRS = {
    "configs/single_optimization_config.json": ["single_optimization"],
    "configs/lambda_optimization_config.json": ["lambda_optimization"],
    "configs/codon_usage_optimization_config.json": ["codon_usage_optimization"],
    "configs/batch_processing_config.json": ["batch_processing"],
    "configs/default_config.json": SCRIPTS,
}


def _flatten(d, out=None):
    out = {} if out is None else out
    for k, v in d.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict):
            _flatten(v, out)
        else:
            out[k] = v
    return out


def _referenced_keys(script):
    """Only keys the script reads from the merged config count as honoured.

    (BUG-BS: an earlier, looser heuristic also matched literal dict keys such
    as DEFAULT_CONFIG's nested "start"/"human", which are not config reads.)
    """
    src = (ROOT / "scripts" / f"{script}.py").read_text()
    return set(re.findall(r"config(?:\.get\(|\[)['\"]([a-z_]+)['\"]", src))


def _expected(cfg):
    keys = set(_flatten(json.loads((ROOT / cfg).read_text())))
    ref = set()
    for script in PAIRS[cfg]:
        ref |= _referenced_keys(script)
    return sorted(keys & ref), sorted(keys - ref)


def test_config_metadata_matches_reality():
    for cfg in PAIRS:
        data = json.loads((ROOT / cfg).read_text())
        honored, ignored = _expected(cfg)
        assert data.get("_honored_keys") == honored, f"{cfg}: honored list drifted"
        assert data.get("_ignored_keys") == ignored, f"{cfg}: ignored list drifted"
        assert set(honored) | set(ignored) == set(honored) | set(ignored)


def test_scripts_readme_lists_the_honored_keys():
    readme = (ROOT / "scripts" / "README.md").read_text()
    section = readme.split("## Configuration", 1)[1].split("\n## ", 1)[0]
    for cfg in PAIRS:
        if cfg.endswith("default_config.json"):
            continue
        honored, _ignored = _expected(cfg)
        script = f"{PAIRS[cfg][0]}.py"
        row = [ln for ln in section.splitlines() if ln.startswith(f"| `{script}` |")]
        assert row, f"no Configuration row for {script}"
        for key in honored:
            assert f"`{key}`" in row[0], f"{script} row omits {key}"


def test_scripts_readme_kwargs_lists_cover_what_the_scripts_read():
    """BUG-BI: the documented **kwargs lists omitted keys the scripts read."""
    readme = (ROOT / "scripts" / "README.md").read_text()
    section = readme.split("## Function Signatures", 1)[1].split("## Return Format", 1)[0]
    for script in SCRIPTS:
        block = section.split(f"### run_{script}()", 1)[1]
        block = block.split("```", 2)[1]
        src = (ROOT / "scripts" / f"{script}.py").read_text()
        read_keys = set(re.findall(r"kwargs(?:\.get\(|\[)['\"]([a-z_]+)['\"]", src))
        # word-boundary match: a bare substring test would accept "organisms"
        # because it appears inside "compare_organisms".
        missing = [k for k in read_keys if not re.search(rf"\b{re.escape(k)}\b", block)]
        assert not missing, f"{script}: kwargs docs omit {missing}"
