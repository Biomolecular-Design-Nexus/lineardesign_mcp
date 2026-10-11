"""src/server.py is documented as chmod +x, so the mode bit must be tracked."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_server_script_mode_is_executable_in_git():
    out = subprocess.run(["git", "ls-files", "-s", "src/server.py"],
                         cwd=str(ROOT), capture_output=True, text=True).stdout
    assert out.startswith("100755"), f"tracked mode is not executable: {out.strip()}"
