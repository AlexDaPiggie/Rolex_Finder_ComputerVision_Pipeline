"""Docs that name repo files must name files that exist."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
needs_agents = pytest.mark.skipif(not (ROOT / "AGENTS.md").exists(), reason="AGENTS.md is a local file, not in git")
PATH_RE = re.compile(r"(?:src|models|experiments|docs|deploy|tests|front_end)/[\w./-]+\.(?:py|json|npz|pt|md|jsx?)")


def test_documented_paths_exist():
    from src.engines.registry import ARTIFACT_SOURCES

    generated = {path.relative_to(ROOT).as_posix() for path in ARTIFACT_SOURCES}  # made by a documented command
    missing = []
    for doc in ("README.md", "AGENTS.md"):
        if doc == "AGENTS.md" and not (ROOT / doc).exists():
            continue  # local file, not in git
        text = (ROOT / doc).read_text(encoding="utf-8")
        for path in sorted(set(PATH_RE.findall(text))):
            if "*" in path or path in generated:
                continue
            if not (ROOT / path).exists():
                missing.append(f"{doc}: {path}")
    assert missing == []


@needs_agents
def test_agents_table_matches_registry():
    from src.engines.registry import ENGINES

    lines = (ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    rows = [line for line in lines if line.startswith("|")]
    wrong = []
    for engine in ENGINES.values():
        expected = [f"`{engine.name}`", engine.status, engine.app, engine.deploy, *engine.also_deploys,
                    *(path.relative_to(ROOT).as_posix() for path in engine.artifacts)]
        row = next((r for r in rows if f"`{engine.name}`" in r), "")
        wrong += [f"{engine.name}: {part}" for part in expected if part and part not in row]
    assert wrong == []


@needs_agents
def test_agents_is_short():
    assert len((ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()) < 60
