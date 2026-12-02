"""
Build the files the fast (SigLIP2, CPU) pipeline needs. Runs on Modal CPU, no GPU.

Writes to the volume under /enc/serve:
    vision.onnx   SigLIP2 B/16 256 image tower
    extra.npz     embeddings not made by modal_encoders.py: centre crops of the real photos, Sky-Dweller photos,
                  the site's variant photos, and the text prompts (variant descriptions, watch / not-watch)

    modal volume put -f rolex-training-data data/skydweller_final/sky_dweller /sky/sky_dweller
    modal run experiments/modal/modal_siglip.py
    modal run experiments/modal/modal_siglip.py::gallery   # after src/training/variant_gallery.py collect
    modal volume get --force rolex-training-data /enc/serve/extra.npz features_out/enc/extra.npz

Then: python -m src.training.siglip_head   (writes models/siglip_head.npz)
"""
import json
from pathlib import Path

import modal

APP_ROOT = Path(__file__).resolve().parents[2]
REPO = "google/siglip2-base-patch16-256"
DATA = "/data"
OUT = f"{DATA}/enc/serve"

app = modal.App("rolex-siglip-build")
volume = modal.Volume.from_name("rolex-training-data")


def download_model():
    from huggingface_hub import snapshot_download

    snapshot_download(REPO, allow_patterns=["*.safetensors", "*.json", "*.model", "*.txt"])


image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.8.0", index_url="https://download.pytorch.org/whl/cpu")
    .pip_install("transformers==4.56.2", "pillow", "numpy", "onnx", "onnxruntime", "sentencepiece", "protobuf")
    .run_function(download_model)
    .add_local_dir(APP_ROOT / "src", remote_path="/app/src", copy=True)
    .add_local_dir(APP_ROOT / "front_end/public/variants", remote_path="/app/variant_photos", copy=True)
    .add_local_file(APP_ROOT / "src/identify/rolex_variants.json", remote_path="/app/catalog.json", copy=True)
    .add_local_file(APP_ROOT / "front_end/src/data/variantPhotos.json", remote_path="/app/variant_photos.json", copy=True)
    .env({"PYTHONPATH": "/app"})
)


@app.function(image=image, cpu=8, memory=8192, timeout=3600, volumes={DATA: volume})
def build() -> dict:
    import io

    import numpy as np
    import onnxruntime as ort
    import torch
    from PIL import Image
    from transformers import AutoModel, AutoTokenizer, SiglipVisionModel

    from src.engines.standard.gate_prompts import NOT_WATCH_PROMPTS, WATCH_PROMPTS
    from src.engines.common.siglip_onnx import centre_crop, load_image, preprocess

    torch.set_num_threads(8)
    out_dir = Path(OUT)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- image tower -> ONNX
    class Tower(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.net = SiglipVisionModel.from_pretrained(REPO, dtype=torch.float32)

        def forward(self, x):
            return self.net(pixel_values=x).pooler_output

    tower = Tower().eval()
    onnx_path = Path("/tmp/vision.onnx")
    with torch.inference_mode():
        torch.onnx.export(tower, torch.rand(1, 3, 256, 256), str(onnx_path), input_names=["x"], output_names=["emb"],
                          dynamic_axes={"x": {0: "n"}, "emb": {0: "n"}}, opset_version=17, dynamo=False)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 8
    session = ort.InferenceSession(str(onnx_path), options, providers=["CPUExecutionProvider"])

    def embed(images: list) -> np.ndarray:
        out = []
        for start in range(0, len(images), 16):
            batch = np.concatenate([preprocess(img) for img in images[start:start + 16]])
            f = session.run(None, {"x": batch})[0]
            out.append(f / np.linalg.norm(f, axis=1, keepdims=True))
        return np.concatenate(out).astype("float32")

    report = {}
    with torch.inference_mode():
        probe = torch.from_numpy(preprocess(Image.new("RGB", (400, 300), (120, 90, 60))))
        a, b = tower(probe).numpy(), session.run(None, {"x": probe.numpy()})[0]
    report["onnx_vs_torch_cosine"] = float((a * b).sum() / np.linalg.norm(a) / np.linalg.norm(b))

    # ---- real photos: centre crops, and parity of this path against the benchmark's embeddings
    shard = Path(f"{DATA}/enc/images/real_00")
    index = np.load(shard.with_suffix(".npz"))
    full_rows = np.flatnonzero(index["views"] == 0)
    blob = shard.with_suffix(".bin").read_bytes()

    def stored(i):
        start, length = int(index["offsets"][i]), int(index["lengths"][i])
        return Image.open(io.BytesIO(blob[start:start + length])).convert("RGB")

    real_files = index["files"][full_rows]
    fulls = [stored(i) for i in full_rows]
    real_full = embed(fulls)
    real_centre = embed([centre_crop(img) for img in fulls])
    bench = np.load(f"{DATA}/enc/features/siglip2-b16-256_real.npz")
    assert (bench["files"] == real_files).all()
    cos = (real_full * bench["emb"][:, 0].astype("float32")).sum(axis=1)
    report["cosine_vs_benchmark"] = {"mean": float(cos.mean()), "min": float(cos.min())}
    print(report, flush=True)

    # ---- Sky-Dweller photos (shop photos): full, 70% centre, 50% centre
    sky_files, sky = [], []
    for path in sorted(Path(f"{DATA}/sky/sky_dweller").glob("*.jpg")):
        img = load_image(path.read_bytes())
        sky_files.append(f"sky_dweller/{path.name}")
        sky.append(embed([img, centre_crop(img, 0.7), centre_crop(img, 0.5)]))
        if len(sky) % 50 == 0:
            print("sky", len(sky), flush=True)

    # ---- the site's variant photos
    photos = json.loads(Path("/app/variant_photos.json").read_text(encoding="utf-8"))
    photo_ids = sorted(photos)
    photo_emb = embed([load_image((Path("/app/variant_photos") / photos[i]["file"]).read_bytes()) for i in photo_ids])

    # ---- text prompts (the text tower is only needed here, not when serving)
    catalog = json.loads(Path("/app/catalog.json").read_text(encoding="utf-8"))
    text_ids = [v["id"] for family in catalog.values() for v in family]
    descriptions = [v["clip_text"] for family in catalog.values() for v in family]
    model = AutoModel.from_pretrained(REPO, dtype=torch.float32).eval()
    tokenizer = AutoTokenizer.from_pretrained(REPO)

    def embed_text(texts: list[str]) -> np.ndarray:
        tokens = tokenizer([t.lower() for t in texts], padding="max_length", max_length=64, truncation=True,
                           return_tensors="pt")
        with torch.inference_mode():
            f = model.get_text_features(input_ids=tokens["input_ids"])
        if not isinstance(f, torch.Tensor):
            f = f.pooler_output
        return (f / f.norm(dim=-1, keepdim=True)).numpy().astype("float32")

    np.savez(out_dir / "extra.npz",
             real_files=real_files, real_full=real_full, real_centre=real_centre,
             sky_files=np.array(sky_files), sky=np.stack(sky),
             photo_ids=np.array(photo_ids), photo_emb=photo_emb,
             text_ids=np.array(text_ids), text_emb=embed_text(descriptions),
             watch_text=embed_text(WATCH_PROMPTS), other_text=embed_text(NOT_WATCH_PROMPTS))
    (out_dir / "vision.onnx").write_bytes(onnx_path.read_bytes())
    volume.commit()
    report.update(real=len(real_files), sky=len(sky_files), variant_photos=len(photo_ids), texts=len(text_ids),
                  onnx_mb=round(onnx_path.stat().st_size / 1e6))
    return report


@app.function(image=image, cpu=8, memory=8192, timeout=1800, volumes={DATA: volume})
def embed_files(blobs: list[bytes]):
    """Embeddings of arbitrary photos, same code path as serving."""
    from src.engines.common.siglip_onnx import ImageEncoder, load_image

    encoder = ImageEncoder(f"{OUT}/vision.onnx", threads=8)
    return [vector for start in range(0, len(blobs), 16)
            for vector in encoder.embed([load_image(b) for b in blobs[start:start + 16]]).astype("float16")]


@app.function(image=image, cpu=4, memory=8192, timeout=900)
def embed_texts(texts: list[str]):
    """L2-normalised text embeddings, for prompts computed once and stored with the head."""
    import torch
    from transformers import AutoModel, AutoTokenizer

    model = AutoModel.from_pretrained(REPO, dtype=torch.float32).eval()
    tokens = AutoTokenizer.from_pretrained(REPO)([t.lower() for t in texts], padding="max_length", max_length=64,
                                                 truncation=True, return_tensors="pt")
    with torch.inference_mode():
        f = model.get_text_features(input_ids=tokens["input_ids"])
    if not isinstance(f, torch.Tensor):
        f = f.pooler_output
    return list((f / f.norm(dim=-1, keepdim=True)).numpy().astype("float32"))


@app.local_entrypoint()
def gallery():
    import numpy as np

    entries = json.loads((APP_ROOT / "benchmarks/variant_gallery.json").read_text(encoding="utf-8"))
    folder = APP_ROOT / "front_end/public/variant_gallery"
    emb = np.stack(embed_files.remote([(folder / e["file"]).read_bytes() for e in entries]))
    np.savez(APP_ROOT / "models/variant_gallery.npz", emb=emb,
             **{key: np.array([e[name] for e in entries]) for key, name in
                (("variant", "variant"), ("path", "file"), ("page", "page"), ("credit", "credit"))})
    print(len(entries), "photos embedded")

    from src.engines.standard.gate_prompts import BRIGHT_DIAL_PROMPTS, PLAIN_DIAL_PROMPTS

    np.savez(APP_ROOT / "models/colour_check.npz", bright=np.stack(embed_texts.remote(BRIGHT_DIAL_PROMPTS)),
             plain=np.stack(embed_texts.remote(PLAIN_DIAL_PROMPTS)))

    refs = json.loads((APP_ROOT / "benchmarks/reference_gallery.json").read_text(encoding="utf-8"))
    names = sorted({e["file"] for e in refs})
    folder = APP_ROOT / "front_end/public/reference_gallery"
    vectors = dict(zip(names, embed_files.remote([(folder / n).read_bytes() for n in names])))
    np.savez(APP_ROOT / "models/reference_gallery.npz", emb=np.stack([vectors[e["file"]] for e in refs]),
             **{key: np.array([e[name] for e in refs]) for key, name in
                (("variant", "variant"), ("ref", "ref"), ("path", "file"), ("page", "page"))})
    print(len(refs), "reference entries embedded")


@app.local_entrypoint()
def main():
    print(json.dumps(build.remote(), indent=2))
