import numpy as np
from PIL import Image

from src.training.dedupe_splits import leaked_paths
from src.training.group_split import group_key, split_groups
from src.training.real_aug import RandomGlare, RandomJpeg


def test_group_key_ignores_hash_and_size_suffix():
    a = "https://cdn.x.com/p/rolex-datejust-steel-watch-179383-49067_f63a6_sm.jpg"
    b = "https://cdn.x.com/p/rolex-datejust-steel-watch-179383-49067_9b2c1_sm.jpg"
    assert group_key(a, "id1") == group_key(b, "id2")
    assert group_key("https://cdn.x.com/p/a.jpg", "fallback") == "fallback"


def test_split_groups_keeps_a_group_in_one_split_and_covers_all_splits():
    groups = [f"g{i}" for i in range(50)]
    assignment = split_groups(groups * 2)  # duplicates are the same group
    assert set(assignment) == set(groups)
    assert set(assignment.values()) == {"train", "val", "test"}
    assert list(assignment.values()).count("train") == 40


def test_random_jpeg_changes_pixels_but_not_size():
    image = Image.fromarray((np.random.default_rng(0).random((64, 64, 3)) * 255).astype("uint8"))
    out = RandomJpeg(quality=(5, 10), p=1.0)(image)
    assert out.size == image.size
    assert np.asarray(out).tolist() != np.asarray(image).tolist()


def test_random_glare_brightens_but_keeps_size():
    image = Image.new("RGB", (80, 60), (40, 40, 40))
    out = RandomGlare(p=1.0, strength=(0.8, 0.8))(image)
    assert out.size == image.size
    assert np.asarray(out).mean() > np.asarray(image).mean()


def test_real_look_chain_keeps_rgb_and_runs():
    from src.training.real_aug import background_mask, real_look_pil

    image = Image.new("RGB", (120, 120), "white")
    image.paste(Image.new("RGB", (60, 60), (30, 30, 30)), (30, 30))
    assert background_mask(np.asarray(image))[0, 0]          # white border is background
    assert not background_mask(np.asarray(image))[60, 60]    # the dark square is not
    out = real_look_pil()(image)
    assert out.mode == "RGB" and out.size[0] > 0


def test_leaked_paths_flags_near_duplicates(tmp_path):
    train, test = tmp_path / "train", tmp_path / "test"
    for folder in (train, test):
        folder.mkdir()
    rng = np.random.default_rng(0)
    base = (rng.random((64, 64, 3)) * 255).astype("uint8")
    other = (rng.random((64, 64, 3)) * 255).astype("uint8")
    Image.fromarray(base).save(train / "x.png")
    Image.fromarray(base).save(test / "copy.png")
    Image.fromarray(other).save(test / "different.png")
    assert leaked_paths(train, test) == [test / "copy.png"]
