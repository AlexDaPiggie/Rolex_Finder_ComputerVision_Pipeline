"""
SigLIP2 B/16 256 image embeddings with ONNX Runtime. No torch, so the CPU container starts fast.

Preprocessing matches the benchmark (experiments/scripts/encoder_test.py): plain square bicubic resize, no centre crop,
so the whole watch and bracelet stay in view; pixels scaled to [-1, 1].
"""
from io import BytesIO

import numpy as np
from PIL import Image, ImageOps

SIZE = 256


def load_image(contents: bytes) -> Image.Image:
    """Decode a photo upright (phone photos store rotation in EXIF), capped at 768 px on the long side."""
    img = ImageOps.exif_transpose(Image.open(BytesIO(contents))).convert("RGB")
    if max(img.size) > 768:
        img.thumbnail((768, 768), Image.BICUBIC)
    return img


def centre_crop(img: Image.Image, fraction: float = 0.7) -> Image.Image:
    """The middle part of the photo: helps when the watch is small in the frame."""
    w, h = img.size
    dx, dy = round(w * (1 - fraction) / 2), round(h * (1 - fraction) / 2)
    return img.crop((dx, dy, w - dx, h - dy))


def preprocess(img: Image.Image) -> np.ndarray:
    """(1, 3, 256, 256) float32."""
    pixels = np.asarray(img.convert("RGB").resize((SIZE, SIZE), Image.BICUBIC), dtype="float32")
    return (pixels / 127.5 - 1.0).transpose(2, 0, 1)[None]


class ImageEncoder:
    def __init__(self, path: str, threads: int = 4):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads  # containers see the host's core count, so set it
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])

    def embed(self, images: list[Image.Image]) -> np.ndarray:
        """L2-normalised embeddings, shape (n, 768)."""
        batch = np.concatenate([preprocess(img) for img in images])
        features = self.session.run(None, {"x": batch})[0]
        return features / np.linalg.norm(features, axis=1, keepdims=True)
