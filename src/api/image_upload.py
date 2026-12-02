"""Decode and validate uploads for the multi-brand search endpoint."""
from io import BytesIO

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from src.engines.common.siglip_onnx import load_image


MAX_BYTES = 15 * 1024 * 1024


def decode_upload(contents: bytes, max_pixels: int | None = None) -> Image.Image:
    """Decode an upload. Without max_pixels: EXIF-rotated RGB (Rolex apps). With it: pixel-capped (watch search)."""
    if max_pixels is None:
        try:
            # EXIF rotation must be applied before detection and classification.
            return ImageOps.exif_transpose(Image.open(BytesIO(contents))).convert("RGB")
        except Exception:
            raise HTTPException(400, "There's something wrong with the uploaded image") from None
    try:
        with Image.open(BytesIO(contents)) as header:
            if header.width * header.height > max_pixels:
                raise HTTPException(413, "Image dimensions exceed the pixel limit")
        return load_image(contents)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "Upload a readable image") from None


def decode_rolex_upload(contents: bytes) -> Image.Image:
    return decode_upload(contents)


def decode_watch_upload(contents: bytes, max_pixels: int) -> Image.Image:
    return decode_upload(contents, max_pixels)
