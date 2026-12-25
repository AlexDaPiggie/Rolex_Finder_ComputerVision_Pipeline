"""
Find a small watch in a photo and crop to it, so it fills the frame and rings, cars or furniture stay out.

The detector is a YOLO11n trained on our photos (experiments/modal/modal_detector.py), run with ONNX Runtime.
It is not used to decide whether there is a watch at all: it was poor at that (experiments/results/detector_swap.json).
"""
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 640
MIN_CONFIDENCE = 0.25
# Only a watch covering less of the photo than this is cropped. Cropping larger ones did not help on the test photos
# (src/evaluation/reference_accuracy.py) and gave a few of them a wrong first reference.
SMALL_WATCH = 0.25
MARGIN = 0.08  # added on each side, as a share of the box
MIN_PIXELS = 24  # a smaller watch has no detail left to read


def letterbox(img: Image.Image) -> tuple[np.ndarray, float, int, int]:
    """((1, 3, 640, 640) pixels, scale, left, top): the photo centred on a grey square, proportions kept."""
    scale = SIZE / max(img.size)
    width, height = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    left, top = (SIZE - width) // 2, (SIZE - height) // 2
    canvas = Image.new("RGB", (SIZE, SIZE), (114, 114, 114))
    canvas.paste(img.convert("RGB").resize((width, height), Image.BILINEAR), (left, top))
    return (np.asarray(canvas, dtype="float32") / 255).transpose(2, 0, 1)[None], scale, left, top


class WatchDetector:
    def __init__(self, path: Path, threads: int = 4):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])

    def find(self, img: Image.Image) -> tuple[float, float, float, float] | None:
        """(left, top, right, bottom) of the most certain watch as shares of the photo, or None."""
        pixels, scale, left, top = letterbox(img)
        x, y, width, height, confidence = self.session.run(None, {"images": pixels})[0][0]
        best = int(confidence.argmax())
        if confidence[best] < MIN_CONFIDENCE:
            return None
        corners = np.array([x[best] - width[best] / 2 - left, y[best] - height[best] / 2 - top,
                            x[best] + width[best] / 2 - left, y[best] + height[best] / 2 - top]) / scale
        return tuple(np.clip(corners / ([img.width, img.height] * 2), 0, 1).tolist())


def small_watch_area(size: tuple[int, int], box: tuple[float, float, float, float] | None) -> tuple[int, int, int, int] | None:
    """The box plus a margin, in pixels of a photo of this size. None without a box, or when the watch is large."""
    if box is None or (box[2] - box[0]) * (box[3] - box[1]) >= SMALL_WATCH:
        return None
    full_width, full_height = size
    left, top, right, bottom = box[0] * full_width, box[1] * full_height, box[2] * full_width, box[3] * full_height
    width, height = right - left, bottom - top
    if min(width, height) < MIN_PIXELS:
        return None
    return (max(0, round(left - MARGIN * width)), max(0, round(top - MARGIN * height)),
            min(full_width, round(right + MARGIN * width)), min(full_height, round(bottom + MARGIN * height)))
