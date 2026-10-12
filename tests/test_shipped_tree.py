"""The tracked tree must work on its own (BUG-DP follow-up).

The workspace has untracked repo/, env/ and jobs/ trees; a user gets only the
tracked files. Extract `git archive HEAD` into a clean directory and assert the
engine-independent surface still loads -- this catches "works here, missing
file in the shipped tree" regressions (e.g. a tracked file dropped by mistake).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECK = (
    "import asyncio, sys; sys.path.insert(0, 'src'); import server; "
    "print(len(asyncio.run(server.mcp.list_tools())))"
)

# Files the runtime imports or reads unconditionally: server.py swallows an
# ImportError for the scripts (so the tool COUNT alone would not notice), while
# src/jobs/manager.py is imported eagerly, so both are listed explicitly.
REQUIRED = (
    "src/server.py",
    "src/jobs/manager.py",
    "scripts/single_optimization.py",
    "scripts/lambda_optimization.py",
    "scripts/codon_usage_optimization.py",
    "scripts/batch_processing.py",
    "scripts/lib/utils.py",
    "examples/data/small_proteins.fasta",
)


def test_git_archive_tree_registers_all_tools(tmp_path):
    archive = tmp_path / "tree.tar"
    subprocess.run(["git", "archive", "-o", str(archive), "HEAD"],
                   cwd=str(ROOT), check=True, capture_output=True)
    subprocess.run(["tar", "-xf", str(archive), "-C", str(tmp_path)],
                   check=True, capture_output=True)
    (tmp_path / "tree.tar").unlink()

    missing = [rel for rel in REQUIRED if not (tmp_path / rel).is_file()]
    assert not missing, f"shipped tree is missing {missing}"

    proc = subprocess.run([sys.executable, "-c", CHECK], cwd=str(tmp_path),
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-800:]
    assert proc.stdout.strip() == "16", proc.stdout
