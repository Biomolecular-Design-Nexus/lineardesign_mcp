"""--config must beat the CLI *default*, and lose to an explicit CLI flag.

scripts/README.md documents `default < config file < explicit CLI flag`, but
`{**DEFAULT_CONFIG, **config, **kwargs}` always received the CLI defaults, so
a config value could never win (BUG-BU).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "single_optimization.py"
BATCH = ROOT / "scripts" / "batch_processing.py"


def _run(args):
    return subprocess.run([sys.executable, *args], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=300)


def test_config_beats_the_cli_default(tmp_path):
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps({"repo_path": "/nonexistent/LinearDesign"}))
    proc = _run([str(SCRIPT), "--protein", "MNDTEAI", "--config", str(cfg)])
    assert proc.returncode != 0, "config's repo_path was ignored"
    assert "/nonexistent/LinearDesign" in (proc.stdout + proc.stderr)


def test_explicit_cli_flag_beats_the_config(tmp_path):
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps({"repo_path": "/nonexistent/LinearDesign"}))
    proc = _run([str(SCRIPT), "--protein", "MNDTEAI", "--config", str(cfg),
                 "--repo-path", "repo/LinearDesign"])
    assert proc.returncode == 0, proc.stderr


def test_without_a_config_the_old_defaults_still_apply(tmp_path):
    assert _run([str(SCRIPT), "--protein", "MNDTEAI"]).returncode == 0
    proc = _run([str(BATCH), "--input", "examples/data/small_proteins.fasta", "--format", "json"])
    assert proc.returncode == 0
    assert proc.stdout.count("Processing batch") == 1  # default chunk covers both


def test_batch_config_batch_size_now_takes_effect(tmp_path):
    cfg = tmp_path / "b.json"
    cfg.write_text(json.dumps({"batch_size": 1}))
    proc = _run([str(BATCH), "--input", "examples/data/small_proteins.fasta",
                 "--format", "json", "--config", str(cfg)])
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.count("Processing batch") == 2
