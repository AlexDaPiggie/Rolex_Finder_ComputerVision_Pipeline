"""Decode uploaded watch photos."""
from io import BytesIO

from fastapi import HTTPException
from PIL import Image, ImageOps


def decode_upload(contents: bytes) -> Image.Image:
    try:
        # EXIF rotation must be applied before detection and classification.
        return ImageOps.exif_transpose(Image.open(BytesIO(contents))).convert("RGB")
    except Exception:
        raise HTTPException(400, "There's something wrong with the uploaded image") from None
