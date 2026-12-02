"""Plumbing shared by the three API apps: CORS policy and size-capped uploads."""
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from src.config import get_settings

MAX_BYTES = 15 * 1024 * 1024
PRODUCTION_ORIGINS = ["https://rolex-finder.vercel.app", "https://rolexfinder.onrender.com"]
ORIGIN_REGEX = r"https://.*\.onrender\.com|http://(localhost|127\.0\.0\.1):\d+"


def add_cors(app: FastAPI, extra_origins: list[str] = []) -> None:
    """One CORS policy for every app. No cookies are used, so credentials stay off."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[*PRODUCTION_ORIGINS, *get_settings().watch_origins, *extra_origins],
        allow_origin_regex=ORIGIN_REGEX,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )


def read_upload(file: UploadFile) -> bytes:
    """Read an upload, refusing anything over MAX_BYTES with a 413."""
    contents = file.file.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise HTTPException(413, "Image exceeds 15 MB")
    return contents
