import re
from pathlib import Path

import pytest

from src.config import get_settings

SRC = Path(__file__).resolve().parents[1] / "src"


def test_defaults(monkeypatch):
    for name in ("ORT_THREADS", "FAMILY_MODEL", "OPEN_SET", "MODEL_DEVICE"):
        monkeypatch.delenv(name, raising=False)
    settings = get_settings()
    assert settings.ort_threads == 4
    assert settings.family_model == "clip_head"
    assert settings.open_set is False


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("ORT_THREADS", "2")
    monkeypatch.setenv("OPEN_SET", "on")
    settings = get_settings()
    assert settings.ort_threads == 2
    assert settings.open_set is True


def test_invalid_device_raises(monkeypatch):
    monkeypatch.setenv("MODEL_DEVICE", "gpu")
    with pytest.raises(ValueError, match="MODEL_DEVICE must be one of: auto, cpu, cuda"):
        get_settings()


def test_no_scattered_getenv():
    pattern = re.compile(r"os\.getenv|os\.environ\.get|os\.environ\[[^\]]*\](?!\s*=)")
    offenders = []
    for path in SRC.rglob("*.py"):
        rel = path.relative_to(SRC).parts
        if path.name == "config.py" and len(rel) == 1:
            continue
        if rel[0] in ("collection", "training"):
            continue
        if pattern.search(path.read_text(encoding="utf-8")):
            offenders.append(str(path.relative_to(SRC)))
    assert offenders == []
