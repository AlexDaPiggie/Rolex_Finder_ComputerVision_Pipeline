"""Cut the map's watches out of their photos into watches/.

    python cutouts.py path/to/isnet-general-use.onnx [tile ...]     # model from the rembg GitHub releases
"""
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).parent
TILES = HERE.parent / "storyboard" / "assets" / "tiles"
NAMES = "037 041 046 034 035 118 105 109 116 019 015 009 024".split()


def cutout(session, im):
    """RGBA cutout, trimmed to the watch."""
    x = np.asarray(im.resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255 - 0.5
    m = session.run(None, {session.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min())
    a = np.clip((cv2.resize(m, im.size, interpolation=cv2.INTER_AREA) - 0.35) / 0.5, 0, 1)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0.4).astype(np.uint8))
    a *= cv2.dilate((lab == 1 + stats[1:, 4].argmax()).astype(np.uint8), np.ones((3, 3)))
    ys, xs = np.where(a > 0.3)
    rgba = np.dstack([np.asarray(im), (a * 255).astype(np.uint8)])
    return Image.fromarray(rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


if __name__ == "__main__":
    session = ort.InferenceSession(sys.argv[1], providers=["CPUExecutionProvider"])
    (HERE / "watches").mkdir(exist_ok=True)
    for name in sys.argv[2:] or NAMES:
        cutout(session, Image.open(TILES / f"{name}.jpg").convert("RGB")).save(HERE / "watches" / f"{name}.png")
