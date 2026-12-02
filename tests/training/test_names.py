import json

from src.training.names import load_family_names


def test_load_family_names_sorted_by_index(tmp_path):
    (tmp_path / "class_mapping.json").write_text(json.dumps({"gmt": 2, "datejust": 0, "daytona": 1}), encoding="utf-8")
    assert load_family_names(tmp_path) == ["datejust", "daytona", "gmt"]
