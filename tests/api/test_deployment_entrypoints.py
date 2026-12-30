"""Resolve the deploy entry point without starting containers or downloading models."""
from pathlib import Path

import pytest


def test_modal_entrypoint_resolves():
    pytest.importorskip("modal")
    from deploy import modal_fast

    root = Path(__file__).resolve().parents[2]
    assert modal_fast.APP_ROOT == root
    assert not (root / "modal_app.py").exists()
    assert not (root / "modal_fast.py").exists()


def test_deploy_needs_no_gitignored_data():
    import re

    root = Path(__file__).resolve().parents[2]
    text = (root / "deploy/modal_fast.py").read_text(encoding="utf-8")
    sources = re.findall(r'APP_ROOT\s*/\s*"([^"]+)"', text)
    assert sources
    assert [s for s in sources if s.startswith("data/")] == []
