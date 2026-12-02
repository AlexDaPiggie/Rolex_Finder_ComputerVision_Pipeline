from io import BytesIO

import pytest
from fastapi import HTTPException
from PIL import Image

from src.api.image_upload import decode_watch_upload


def test_watch_upload_validates_dimensions_and_invalid_data():
    stream = BytesIO()
    Image.new("RGB", (10, 8)).save(stream, "PNG")
    assert decode_watch_upload(stream.getvalue(), 80).size == (10, 8)
    with pytest.raises(HTTPException) as too_large:
        decode_watch_upload(stream.getvalue(), 79)
    assert too_large.value.status_code == 413
    with pytest.raises(HTTPException) as invalid:
        decode_watch_upload(b"invalid", 80)
    assert invalid.value.status_code == 400


def test_decode_upload_without_pixel_limit():
    from src.api.image_upload import decode_upload

    stream = BytesIO()
    Image.new("RGB", (10, 8)).save(stream, "PNG")
    assert decode_upload(stream.getvalue()).size == (10, 8)
    with pytest.raises(HTTPException) as invalid:
        decode_upload(b"invalid")
    assert invalid.value.status_code == 400
