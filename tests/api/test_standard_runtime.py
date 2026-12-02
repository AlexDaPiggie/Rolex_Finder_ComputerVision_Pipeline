from src.inference import rolex_standard_runtime as runtime


class ExistingPath:
    def exists(self):
        return True


def test_heads_are_loaded_lazily_and_cached(monkeypatch):
    loads = []
    monkeypatch.setattr(runtime, "HEAD_PATH", ExistingPath())
    monkeypatch.setattr(runtime, "_head", None)
    monkeypatch.delenv("FAMILY_MODEL", raising=False)
    monkeypatch.setattr(runtime.torch, "load", lambda *args, **kwargs: loads.append((args, kwargs)) or {"head": 1})
    assert loads == []
    assert runtime.get_head() == {"head": 1}
    assert runtime.get_head() == {"head": 1}
    assert len(loads) == 1
    assert loads[0][1]["weights_only"] is True


def test_disabled_heads_remain_disabled_without_loading(monkeypatch):
    monkeypatch.setattr(runtime, "HEAD_PATH", ExistingPath())
    monkeypatch.setattr(runtime, "VARIANT_HEAD_PATH", ExistingPath())
    monkeypatch.setattr(runtime, "OPEN_SET_PATH", ExistingPath())
    monkeypatch.setattr(runtime, "_head", None)
    monkeypatch.setattr(runtime, "_variant_head", None)
    monkeypatch.setattr(runtime, "_open_set", None)
    monkeypatch.setenv("FAMILY_MODEL", "effnet")
    monkeypatch.setenv("VARIANT_MODEL", "zero_shot")
    monkeypatch.delenv("OPEN_SET", raising=False)
    monkeypatch.setattr(runtime.torch, "load", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("loaded")))
    assert runtime.get_head() is None
    assert runtime.get_variant_head() is None
    assert runtime.get_open_set() is None


def test_head_only_does_not_load_effnet(monkeypatch):
    calls = []
    monkeypatch.setattr(runtime, "model", None)
    monkeypatch.setattr(runtime, "get_head", lambda: {"class_names": ["a"]})
    monkeypatch.setattr(runtime, "load_model", lambda: calls.append("load"))
    runtime.ensure_family_model()
    assert calls == []


def test_missing_everything_raises_runtime_error(monkeypatch, tmp_path):
    import pytest

    monkeypatch.setattr(runtime, "model", None)
    monkeypatch.setattr(runtime, "class_names", [])
    monkeypatch.setattr(runtime, "get_head", lambda: None)
    monkeypatch.setattr(runtime, "MODEL_PATH", tmp_path / "missing.pt")
    with pytest.raises(RuntimeError, match="No family model available"):
        runtime.ensure_family_model()
