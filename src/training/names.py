"""Family names in class-index order, the way every training and evaluation script needs them."""
import json
from pathlib import Path


def load_family_names(root: Path) -> list[str]:
    """Names from root/class_mapping.json, ordered by their class index."""
    mapping = json.loads((Path(root) / "class_mapping.json").read_text(encoding="utf-8"))
    return [name for name, _ in sorted(mapping.items(), key=lambda item: item[1])]
