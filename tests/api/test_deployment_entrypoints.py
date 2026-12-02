"""Resolve compatibility entry points without starting containers or downloading models."""
from pathlib import Path

import pytest


def test_root_dockerfile_preserves_default_build_command():
    root = Path(__file__).resolve().parents[2]
    assert (root / "Dockerfile").read_bytes() == (root / "deploy/Dockerfile").read_bytes()


def test_modal_compatibility_entrypoints_resolve():
    pytest.importorskip("modal")
    from modal.cli.import_refs import import_app
    from deploy import modal_fast, modal_standard

    assert import_app("modal_app.py").name == modal_standard.app.name
    assert import_app("modal_fast.py").name == modal_fast.app.name
    root = Path(__file__).resolve().parents[2]
    assert modal_standard.APP_ROOT == root
    assert modal_fast.APP_ROOT == root


def test_standard_deploy_needs_no_gitignored_data():
    import re

    root = Path(__file__).resolve().parents[2]
    sources = []
    for name in ("Dockerfile", "deploy/Dockerfile"):
        for line in (root / name).read_text(encoding="utf-8").splitlines():
            if line.startswith("COPY "):
                sources.append(line.split()[1])
    modal_text = (root / "deploy/modal_standard.py").read_text(encoding="utf-8")
    sources += re.findall(r'APP_ROOT\s*/\s*"([^"]+)"', modal_text)
    assert sources
    assert [s for s in sources if s.startswith("data/")] == []
