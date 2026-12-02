"""Resolve compatibility entry points without starting containers or downloading models."""
from pathlib import Path

import pytest


def test_deploy_has_single_dockerfile():
    root = Path(__file__).resolve().parents[2]
    assert not (root / "Dockerfile").exists()
    assert (root / "deploy/Dockerfile").exists()


def test_modal_entrypoints_resolve():
    pytest.importorskip("modal")
    from deploy import modal_fast, modal_standard

    root = Path(__file__).resolve().parents[2]
    assert modal_standard.APP_ROOT == root
    assert modal_fast.APP_ROOT == root
    assert modal_standard.app.name != modal_fast.app.name
    assert not (root / "modal_app.py").exists()
    assert not (root / "modal_fast.py").exists()


def test_standard_deploy_needs_no_gitignored_data():
    import re

    root = Path(__file__).resolve().parents[2]
    sources = []
    for name in ("deploy/Dockerfile",):
        for line in (root / name).read_text(encoding="utf-8").splitlines():
            if line.startswith("COPY "):
                sources.append(line.split()[1])
    modal_text = (root / "deploy/modal_standard.py").read_text(encoding="utf-8")
    sources += re.findall(r'APP_ROOT\s*/\s*"([^"]+)"', modal_text)
    assert sources
    assert [s for s in sources if s.startswith("data/")] == []
