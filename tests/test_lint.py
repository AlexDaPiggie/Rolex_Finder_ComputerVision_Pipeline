"""Dead code and unused imports fail the build."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pyflakes_clean():
    result = subprocess.run([sys.executable, "-m", "pyflakes", "src", "deploy"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
