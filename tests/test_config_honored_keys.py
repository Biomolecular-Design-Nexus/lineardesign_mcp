"""configs/*.json must state which keys really take effect (BUG-BH/BS/BT).

The scripts merge {**DEFAULT_CONFIG, **config, **kwargs}, and kwargs always
carries the CLI value *including its default*, so a CLI-bound key can never be
set from the config file. Earlier rounds used progressively stricter
definitions; this one records the effective set explicitly.
"""
import ast
import json
import re
import subprocess
import sys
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


def _config_reads(script):
    src = (ROOT / "scripts" / f"{script}.py").read_text()
    return set(re.findall(r"config(?:\.get\(|\[)['\"]([a-z_]+)['\"]", src))


def _always_overridden(script):
    """kwargs keys the script always passes (CLI value incl. its default)."""
    tree = ast.parse((ROOT / "scripts" / f"{script}.py").read_text())
    keys = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "kwargs":
                    keys |= {k.value for k in node.value.keys
                             if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    return keys


def _expected(cfg):
    keys = set(_flatten(json.loads((ROOT / cfg).read_text())))
    reads, over = set(), set()
    for script in PAIRS[cfg]:
        reads |= _config_reads(script)
        over |= _always_overridden(script)
    effective = keys & reads - over
    overridden = keys & reads & over
    ignored = keys - effective - overridden
    return sorted(effective), sorted(overridden), sorted(ignored)


def test_config_metadata_matches_reality():
    for cfg in PAIRS:
        data = json.loads((ROOT / cfg).read_text())
        effective, overridden, ignored = _expected(cfg)
        assert data.get("_effective_keys") == effective, f"{cfg}: effective drifted"
        assert data.get("_read_but_overridden_keys") == overridden, f"{cfg}: overridden drifted"
        assert data.get("_ignored_keys") == ignored, f"{cfg}: ignored drifted"


def test_scripts_readme_lists_the_effective_keys():
    readme = (ROOT / "scripts" / "README.md").read_text()
    section = readme.split("## Configuration", 1)[1].split("\n## ", 1)[0]
    for cfg in PAIRS:
        if cfg.endswith("default_config.json"):
            continue
        effective, _, _ = _expected(cfg)
        script = f"{PAIRS[cfg][0]}.py"
        row = [ln for ln in section.splitlines() if ln.startswith(f"| `{script}` |")]
        assert row, f"no Configuration row for {script}"
        for key in effective:
            assert f"`{key}`" in row[0], f"{script} row omits {key}"


# --- empirical confirmation of the stated model -------------------------


def test_config_binary_command_really_takes_effect(tmp_path):
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps({"binary_command": "/nonexistent/python2"}))
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "single_optimization.py"),
         "--protein", "MNDTEAI", "--config", str(cfg)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode != 0  # the bogus command was used


def test_config_batch_size_is_overridden_by_the_cli_default(tmp_path):
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps({"batch_size": 1}))
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "batch_processing.py"),
         "--input", "examples/data/small_proteins.fasta", "--format", "json",
         "--config", str(cfg)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300,
    )
    # 2 sequences with batch_size 1 would log two batches; the CLI default (50)
    # wins, so only one batch runs.
    assert proc.stdout.count("Processing batch") == 1
