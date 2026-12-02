"""Docs that name repo files must name files that exist."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH_RE = re.compile(r"(?:src|models|experiments|docs|deploy|tests|front_end)/[\w./-]+\.(?:py|json|npz|pt|md|jsx?)")


def test_documented_paths_exist():
    missing = []
    for doc in ("README.md", "AGENTS.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        for path in sorted(set(PATH_RE.findall(text))):
            if "*" in path:
                continue
            if not (ROOT / path).exists():
                missing.append(f"{doc}: {path}")
    assert missing == []
