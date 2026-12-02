"""Cached catalog/encoder lifecycle and bound policy loading."""
import copy
import hashlib
import json

from src.config import get_settings
from threading import Lock
from time import monotonic

from src.engines.watch_search.policy import validate_result_policy
from src.engines.watch_search.index import WatchIndex
from src.engines.watch_search.encoder import make_encoder


FAILURE_SECONDS = 30
_lock = Lock()
_loaded = None
_failure = None  # (exception, monotonic time)
_policies = {}


def _load():
    path = get_settings().watch_index
    index = WatchIndex.load(path)
    index.index_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    return index, make_encoder(index.encoder_id)


def load_runtime():
    """Index and encoder, loaded once. A failed load is remembered for FAILURE_SECONDS and re-raised."""
    global _loaded, _failure
    if _loaded is not None:
        return _loaded
    with _lock:
        if _loaded is not None:
            return _loaded
        if _failure is not None:
            if monotonic() - _failure[1] < FAILURE_SECONDS:
                raise _failure[0]
            _failure = None
        try:
            _loaded = _load()
        except Exception as error:
            _failure = (error, monotonic())
            raise
        return _loaded


def _reset():
    global _loaded, _failure
    with _lock:
        _loaded = None
        _failure = None


load_runtime.cache_clear = _reset


def load_result_policy(index):
    policy_path = get_settings().watch_result_policy
    if policy_path is None:
        raise ValueError("WATCH_RESULT_POLICY is not configured")
    index_sha256 = getattr(index, "index_sha256", None)
    if not isinstance(index_sha256, str) or len(index_sha256) != 64:
        index_path = get_settings().watch_index
        index_sha256 = hashlib.sha256(index_path.read_bytes()).hexdigest()
    key = (str(policy_path), policy_path.stat().st_mtime_ns, index_sha256)
    cached = _policies.get(key)
    if cached is None:
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        cached = validate_result_policy(policy, index_sha256)
        _policies.clear()
        _policies[key] = cached
    return copy.deepcopy(cached)
