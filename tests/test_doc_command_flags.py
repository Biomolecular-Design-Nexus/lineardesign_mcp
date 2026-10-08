"""Every --flag shown in the README command examples must exist in its script (Bug C-line).

Guards the doc<->code contract: a documented command that uses a flag the CLI
does not define would fail with argparse exit code 2 (this is how BUG-N --
use_case_2 --protein -- was found).
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["examples/README.md", "scripts/README.md"]
CMD_RE = re.compile(r"^\s*(?:\$\s*)?python3?\s+(scripts/\S+\.py|examples/\S+\.py)(.*)$")


def _commands():
    for doc in DOCS:
        for line in (ROOT / doc).read_text().splitlines():
            m = CMD_RE.match(line)
            if m:
                yield doc, m.group(1), m.group(2)


def _accepted_flags(script):
    proc = subprocess.run(
        [sys.executable, str(ROOT / script), "--help"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=60,
    )
    return set(re.findall(r"--[a-z][a-z0-9-]*", proc.stdout))


COMMANDS = list(_commands())


@pytest.mark.parametrize("doc,script,args", COMMANDS, ids=[f"{d}:{s.split('/')[-1]}" for d, s, _ in COMMANDS])
def test_documented_flags_exist(doc, script, args):
    used = set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*", args))
    accepted = _accepted_flags(script)
    unknown = {f for f in used if f not in accepted}
    assert not unknown, f"{doc} uses {sorted(unknown)} not accepted by {script} ({sorted(accepted)})"
