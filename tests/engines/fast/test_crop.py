import numpy as np
import pytest
from PIL import Image

from src.engines.fast import crop


def detector(boxes):
    """A WatchDetector whose model answers boxes: (centre x, centre y, width, height, confidence) at 640 px."""
    class Session:
        def run(self, _, inputs):
            assert inputs["images"].shape == (1, 3, 640, 640)
            return [np.array(boxes, dtype="float32").T[None]]

    made = object.__new__(crop.WatchDetector)
    made.session = Session()
    return made


def test_box_is_mapped_back_from_the_grey_square():
    # a 200 x 100 photo fills the full width and rows 160 to 480 of the square
    found = detector([(320, 320, 64, 32, 0.9), (100, 200, 50, 50, 0.4)]).find(Image.new("RGB", (200, 100)))
    assert found == pytest.approx((0.45, 0.45, 0.55, 0.55))


def test_unsure_detector_finds_nothing():
    assert detector([(320, 320, 64, 32, 0.2)]).find(Image.new("RGB", (200, 100))) is None


def test_box_is_kept_inside_the_photo():
    found = detector([(0, 320, 640, 640, 0.9)]).find(Image.new("RGB", (200, 200)))
    assert found == pytest.approx((0, 0, 0.5, 1))


def test_small_watch_is_cropped_with_a_margin():
    photo = Image.new("RGB", (1000, 1000))
    assert crop.crop_small_watch(photo, (0.4, 0.4, 0.6, 0.6)).size == (232, 232)
    assert crop.crop_small_watch(photo, (0, 0, 0.2, 0.2)).size == (216, 216)  # stays inside


def test_no_crop_without_a_usable_box():
    photo = Image.new("RGB", (1000, 1000))
    assert crop.crop_small_watch(photo, None) is None
    assert crop.crop_small_watch(photo, (0.5, 0.5, 0.51, 0.51)) is None


def test_large_watch_is_not_cropped():
    assert crop.crop_small_watch(Image.new("RGB", (1000, 1000)), (0.1, 0.1, 0.9, 0.9)) is None
