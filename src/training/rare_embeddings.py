"""
Incremental CPU ONNX embedding updates for variant_gallery.npz and features_out/enc/extra.npz.

    python -m src.training.rare_embeddings

Reuses existing embeddings in models/variant_gallery.npz so only newly added gallery photos are embedded,
then adds any new site photo prototypes into features_out/enc/extra.npz before retraining siglip_head.npz.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from src.engines.common.siglip_onnx import ImageEncoder, load_image

ROOT = Path(__file__).resolve().parents[2]
GALLERY_LIST = ROOT / "experiments/results/variant_gallery.json"
GALLERY_DIR = ROOT / "assets/gallery/variant_gallery"
GALLERY_NPZ = ROOT / "models/variant_gallery.npz"
VARIANT_PHOTOS = ROOT / "assets/variantPhotos.json"
VARIANTS_DIR = ROOT / "assets/gallery/variants"
EXTRA_NPZ = ROOT / "features_out/enc/extra.npz"
SIGLIP_ONNX = ROOT / "models/siglip_vision.onnx"


def _embed_paths(paths: list[Path], encoder: ImageEncoder, batch_size: int = 16) -> np.ndarray:
    if not paths:
        return np.zeros((0, 768), dtype="float16")
    out = []
    for start in range(0, len(paths), batch_size):
        imgs = [load_image(p.read_bytes()) for p in paths[start : start + batch_size]]
        out.append(encoder.embed(imgs).astype("float16"))
    return np.concatenate(out, axis=0)


def update_variant_gallery_embeddings(
    gallery_list_path: Path = GALLERY_LIST,
    gallery_dir: Path = GALLERY_DIR,
    out_npz: Path = GALLERY_NPZ,
    siglip_onnx: Path = SIGLIP_ONNX,
    threads: int = 4,
    encoder: ImageEncoder | None = None,
) -> tuple[int, int]:
    """Rebuild models/variant_gallery.npz incrementally, embedding only new gallery files."""
    entries = json.loads(gallery_list_path.read_text(encoding="utf-8"))
    cached: dict[str, np.ndarray] = {}
    if out_npz.is_file():
        with np.load(out_npz, allow_pickle=False) as existing:
            for path_str, vec in zip(existing["path"], existing["emb"]):
                cached[str(path_str)] = vec.astype("float16")

    missing_idx = [i for i, e in enumerate(entries) if e["file"] not in cached]
    if missing_idx:
        enc = encoder or ImageEncoder(str(siglip_onnx), threads=threads)
        new_vecs = _embed_paths([gallery_dir / entries[i]["file"] for i in missing_idx], enc)
        for i, vec in zip(missing_idx, new_vecs):
            cached[entries[i]["file"]] = vec

    emb = np.stack([cached[e["file"]] for e in entries]).astype("float16")
    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        out_npz,
        emb=emb,
        variant=np.array([e["variant"] for e in entries]),
        path=np.array([e["file"] for e in entries]),
        page=np.array([e["page"] for e in entries]),
        credit=np.array([e["credit"] for e in entries]),
    )
    print(f"variant_gallery.npz: {len(entries)} photos ({len(missing_idx)} newly embedded)")
    return len(entries), len(missing_idx)


def update_extra_photo_embeddings(
    variant_photos_path: Path = VARIANT_PHOTOS,
    variants_dir: Path = VARIANTS_DIR,
    gallery_npz: Path = GALLERY_NPZ,
    extra_npz: Path = EXTRA_NPZ,
    siglip_onnx: Path = SIGLIP_ONNX,
    threads: int = 4,
    encoder: ImageEncoder | None = None,
) -> tuple[int, int]:
    """Append missing site/gallery variant prototypes into features_out/enc/extra.npz."""
    with np.load(extra_npz, allow_pickle=False) as handle:
        data = {key: handle[key] for key in handle.files}

    existing_ids = [str(i) for i in data["photo_ids"]]
    existing_set = set(existing_ids)
    existing_emb = data["photo_emb"].astype("float32")

    gallery_by_var: dict[str, list[np.ndarray]] = {}
    if gallery_npz.is_file():
        with np.load(gallery_npz, allow_pickle=False) as g:
            for vid, vec in zip(g["variant"], g["emb"]):
                gallery_by_var.setdefault(str(vid), []).append(vec.astype("float32"))

    site_photos = json.loads(variant_photos_path.read_text(encoding="utf-8"))
    new_ids: list[str] = []
    new_vecs: list[np.ndarray] = []
    to_embed: list[tuple[str, Path]] = []

    for vid in sorted(site_photos):
        if vid in existing_set:
            continue
        if vid in gallery_by_var:
            mean = np.stack(gallery_by_var[vid]).mean(axis=0)
            mean = (mean / np.linalg.norm(mean)).astype("float32")
            new_ids.append(vid)
            new_vecs.append(mean)
        else:
            img_path = variants_dir / site_photos[vid]["file"]
            if img_path.is_file():
                to_embed.append((vid, img_path))

    if to_embed:
        enc = encoder or ImageEncoder(str(siglip_onnx), threads=threads)
        vecs = _embed_paths([p for _, p in to_embed], enc).astype("float32")
        for (vid, _), vec in zip(to_embed, vecs):
            new_ids.append(vid)
            new_vecs.append(vec)

    if new_ids:
        data["photo_ids"] = np.array(existing_ids + new_ids)
        data["photo_emb"] = np.concatenate([existing_emb, np.stack(new_vecs)], axis=0).astype("float32")
        np.savez(extra_npz, **data)

    total = len(data["photo_ids"])
    print(f"extra.npz: {total} photo prototypes ({len(new_ids)} newly added)")
    return total, len(new_ids)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Incrementally update SigLIP2 gallery and extra photo embeddings.")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args(argv)
    update_variant_gallery_embeddings(threads=args.threads)
    update_extra_photo_embeddings(threads=args.threads)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
