from io import BytesIO

import pytest
from fastapi import HTTPException
from PIL import Image

from src.api.image_upload import decode_upload


def test_decode_upload_reads_images_and_rejects_junk():
    stream = BytesIO()
    Image.new("RGB", (10, 8)).save(stream, "PNG")
    assert decode_upload(stream.getvalue()).size == (10, 8)
    with pytest.raises(HTTPException) as invalid:
        decode_upload(b"invalid")
    assert invalid.value.status_code == 400
