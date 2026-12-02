import hashlib

from src.inference import watch_search_runtime as runtime


def test_index_and_encoder_are_loaded_once_and_bound_to_index_bytes(monkeypatch):
    class PathStub:
        def read_bytes(self):
            return b"index"

    index = type("Index", (), {"encoder_id": "encoder"})()
    calls = []
    monkeypatch.setattr(runtime, "get_settings", lambda: type("S", (), {"watch_index": PathStub()})())
    monkeypatch.setattr(runtime.WatchIndex, "load", lambda path: calls.append("index") or index)
    monkeypatch.setattr(runtime, "make_encoder", lambda name: calls.append(name) or object())
    runtime.load_runtime.cache_clear()
    try:
        first = runtime.load_runtime()
        assert runtime.load_runtime() is first
        assert calls == ["index", "encoder"]
        assert index.index_sha256 == hashlib.sha256(b"index").hexdigest()
    finally:
        runtime.load_runtime.cache_clear()


def test_policy_read_once_until_file_changes(monkeypatch, tmp_path):
    import os
    from pathlib import Path

    policy_file = tmp_path / "policy.json"
    policy_file.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("WATCH_RESULT_POLICY", str(policy_file))
    monkeypatch.setattr(runtime, "validate_result_policy", lambda policy, sha: {"sha": sha})
    index = type("Index", (), {"index_sha256": "a" * 64})()
    reads = []
    original = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: reads.append(self) or original(self, *a, **k))
    for _ in range(3):
        assert runtime.load_result_policy(index) == {"sha": "a" * 64}
    assert len(reads) == 1
    stat = policy_file.stat()
    os.utime(policy_file, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
    runtime.load_result_policy(index)
    assert len(reads) == 2


def test_failed_runtime_not_retried_within_window(monkeypatch, tmp_path):
    import pytest

    calls = []

    def boom(path):
        calls.append(path)
        raise OSError("missing index")

    monkeypatch.setenv("WATCH_INDEX", str(tmp_path / "missing.npz"))
    monkeypatch.setattr(runtime.WatchIndex, "load", boom)
    runtime.load_runtime.cache_clear()
    try:
        for _ in range(2):
            with pytest.raises(OSError):
                runtime.load_runtime()
        assert len(calls) == 1
    finally:
        runtime.load_runtime.cache_clear()
