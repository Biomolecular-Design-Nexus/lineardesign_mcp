"""--config files must actually take effect, including their nested sections (BUG-I).

configs/*.json group settings under section keys
(sequence_validation.valid_amino_acids, output.*), but the scripts merged the
raw dict at the top level, so those documented keys were silently ignored.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_nested_config_key_changes_cli_behaviour(tmp_path):
    cfg = tmp_path / "restrictive.json"
    cfg.write_text(json.dumps({"sequence_validation": {"valid_amino_acids": "M"}}))
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/single_optimization.py"),
         "--protein", "MNDTEAI", "--config", str(cfg)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode != 0, proc.stdout[-800:]
    assert "Invalid protein sequence" in proc.stderr


def test_top_level_config_key_still_applies(tmp_path):
    cfg = tmp_path / "lenient.json"
    cfg.write_text(json.dumps({"validate_sequences": False, "valid_amino_acids": "M"}))
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/single_optimization.py"),
         "--protein", "MNDTEAI", "--config", str(cfg)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-800:]


def test_flatten_config_unit():
    sys.path.insert(0, str(ROOT / "scripts"))
    from lib.utils import flatten_config

    assert flatten_config({"a": {"b": 1}, "c": 2, "_meta": {"x": 0}}) == {"b": 1, "c": 2}


REAL_CONFIGS = [
    ("single_optimization.py", ["--protein", "MNDTEAI"], "single_optimization_config.json"),
    ("lambda_optimization.py", ["--sequences", "MNDTEAI", "--lambda", "1"], "lambda_optimization_config.json"),
    ("codon_usage_optimization.py", ["--protein", "MNDTEAI", "--organism", "human"], "codon_usage_optimization_config.json"),
    ("batch_processing.py", ["--input", str(ROOT / "examples/data/small_proteins.fasta")], "batch_processing_config.json"),
]


def test_shipped_config_files_are_accepted_by_their_scripts(tmp_path):
    for script, extra, cfg in REAL_CONFIGS:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script), *extra,
             "--config", str(ROOT / "configs" / cfg), "--output-dir", str(tmp_path / script)],
            cwd=str(ROOT), capture_output=True, text=True, timeout=300,
        )
        assert proc.returncode == 0, f"{script}: {proc.stderr[-500:]}"
