import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from src.api import fast_app, standard_app, watch_search_app
from src.api.shared import MAX_BYTES, read_upload

APPS = [
    pytest.param(standard_app.app, "/predict", id="standard"),
    pytest.param(fast_app.app, "/predict", id="fast"),
    pytest.param(watch_search_app.app, "/identify", id="watch"),
]


@pytest.mark.parametrize("app,path", APPS)
def test_cors_allows_production_origin(app, path):
    reply = TestClient(app).options(path, headers={
        "Origin": "https://rolex-finder.vercel.app", "Access-Control-Request-Method": "POST"})
    assert reply.headers.get("access-control-allow-origin") == "https://rolex-finder.vercel.app"
    assert "access-control-allow-credentials" not in reply.headers


@pytest.mark.parametrize("app,path", APPS)
def test_cors_rejects_unknown_origin(app, path):
    reply = TestClient(app).options(path, headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in reply.headers


def test_cors_allows_configured_watch_origin(monkeypatch):
    monkeypatch.setenv("WATCH_ORIGINS", "https://finder.example")
    from fastapi import FastAPI
    from src.api.shared import add_cors
    app = FastAPI()
    add_cors(app)
    reply = TestClient(app).options("/x", headers={
        "Origin": "https://finder.example", "Access-Control-Request-Method": "POST"})
    assert reply.headers.get("access-control-allow-origin") == "https://finder.example"


@pytest.mark.parametrize("app,path", APPS)
def test_read_upload_413(app, path):
    big = b"0" * (MAX_BYTES + 1)
    reply = TestClient(app).post(path, files={"file": ("big.jpg", big, "image/jpeg")})
    assert reply.status_code == 413


def test_read_upload_returns_bytes():
    class Upload:
        class file:
            @staticmethod
            def read(n):
                return b"abc"[:n]
    assert read_upload(Upload) == b"abc"


def test_read_upload_raises_413_over_limit():
    class Upload:
        class file:
            @staticmethod
            def read(n):
                return b"0" * n
    with pytest.raises(HTTPException) as caught:
        read_upload(Upload)
    assert caught.value.status_code == 413
