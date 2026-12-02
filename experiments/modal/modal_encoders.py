"""
Modal jobs to compare image encoders (candidates to replace CLIP B/16) on identical pixels.

1. render: write every image the encoders will see once (retailer views with seeded real-look augmentation,
   and the full/crop/aligned/dial views of the real photos from the live Grounding DINO path) to /enc/images.
2. embed: embed all of them with each encoder, to /enc/features/<model>_{train,val,test,real}.npz.
3. bench: CPU speed of each image tower on a 4-core container (torch, and ONNX Runtime for chosen models).

Nothing here writes to /models. Evaluation: experiments/scripts/encoder_test.py.

Run (Git Bash: export MSYS_NO_PATHCONV=1 PYTHONUTF8=1):
    modal run experiments/modal/modal_encoders.py::smoke
    modal run experiments/modal/modal_encoders.py::render
    modal run experiments/modal/modal_encoders.py::embed
    (download the features file by file: see experiments/scripts/encoder_test.py)
    modal run experiments/modal/modal_encoders.py::bench --onnx clip-b16,<best>,<second>
"""
import json
import time
from pathlib import Path

import modal

APP_ROOT = Path(__file__).resolve().parents[2]
app = modal.App("rolex-encoders")
volume = modal.Volume.from_name("rolex-training-data", create_if_missing=True)
hf_secret = modal.Secret.from_name("rolex-huggingface", required_keys=["HF_TOKEN"])
DATA = "/data"
SPLITS = ("train", "val", "test")
MAX_SIDE = 768

CLIP_STATS = ((0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711))
HALF_STATS = ((0.5, 0.5, 0.5), (0.5, 0.5, 0.5))
IMAGENET_STATS = ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))

# tag: (hub id, kind, input size, (mean, std), batch size on L4)
MODELS = {
    "clip-b16": ("openai/clip-vit-base-patch16", "clip", 224, CLIP_STATS, 256),
    "siglip2-b16-256": ("google/siglip2-base-patch16-256", "siglip", 256, HALF_STATS, 256),
    "siglip2-b16-384": ("google/siglip2-base-patch16-384", "siglip", 384, HALF_STATS, 128),
    "dinov2-base": ("facebook/dinov2-base", "dinov2", 224, IMAGENET_STATS, 256),
    "marqo-ecom-b": ("Marqo/marqo-ecommerce-embeddings-B", "open_clip", 224, None, 256),  # stats from its own config
    "siglip2-so400m-384": ("google/siglip2-so400m-patch14-384", "siglip", 384, HALF_STATS, 64),
}


def download_models():
    import os

    from huggingface_hub import model_info, snapshot_download
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    token = os.environ["HF_TOKEN"]
    AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-base", token=token)
    AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-base", token=token)
    licences = {}
    for tag, (repo, kind, *_rest) in MODELS.items():
        info = model_info(repo, token=token)
        card = info.card_data.to_dict() if info.card_data else {}
        licences[tag] = {"repo": repo, "licence": card.get("license"), "gated": bool(info.gated), "revision": info.sha}
        files = [f.rfilename for f in info.siblings]
        weights = "*.safetensors" if any(f.endswith(".safetensors") for f in files) else "*.bin"
        snapshot_download(repo, token=token, allow_patterns=[weights, "*.json", "*.txt", "*.model"])
    os.makedirs("/opt/enc", exist_ok=True)
    Path("/opt/enc/licences.json").write_text(json.dumps(licences, indent=2))
    print(json.dumps(licences, indent=2))


image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0")
    .pip_install_from_requirements(str(APP_ROOT / "requirements-api.txt"))
    .pip_install("open_clip_torch", "onnx", "onnxruntime", "sentencepiece", "protobuf")
    .env({"HF_HOME": "/root/.cache/huggingface"})
    .run_function(download_models, secrets=[hf_secret])
    .add_local_dir(APP_ROOT / "src", remote_path="/app/src", copy=True)
    .add_local_file(
        APP_ROOT / "data/processed/class_mapping.json", remote_path="/app/data/processed/class_mapping.json", copy=True
    )
    .env({"PYTHONPATH": "/app"})
    .workdir("/app")
)


def _class_index() -> dict[str, int]:
    return json.loads(Path("/app/data/processed/class_mapping.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------------------- render


def _retailer_items(split: str, n_aug: int) -> list:
    """Same order and scheme as modal_improve.extract_split. (path, label, view, copy); copy 0 is the clean image."""
    index = _class_index()
    items = []
    for view, root in (("orig", f"{DATA}/grouped"), ("dial", f"{DATA}/grouped_crops")):
        for path in sorted((Path(root) / split).glob("*/*.jpg")):
            label = index.get(path.parent.name)
            if label is None:
                continue
            copies = n_aug if split == "train" else 1
            items.extend((str(path), label, view, c) for c in range(copies + 1))
    return items


def _jpeg(img) -> bytes:
    import io

    from PIL import Image

    scale = MAX_SIDE / max(img.size)
    if scale < 1:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.BICUBIC)
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=95)
    return buffer.getvalue()


def _render_one(job):
    """Render one retailer item. Seeded by its key, so the pixels do not depend on worker or shard order."""
    import hashlib
    import random

    import numpy as np
    import torch
    from PIL import Image

    from src.training.real_aug import real_look_pil

    split, (path, label, view, copy) = job
    path = Path(path)
    key = f"{split}/{path.parent.name}/{path.stem}"
    img = Image.open(path).convert("RGB")
    if copy:
        seed = int(hashlib.md5(f"{key}|{view}|{copy}".encode()).hexdigest()[:8], 16)
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        img = real_look_pil()(img)
    return _jpeg(img), key, label, 0 if view == "orig" else 1, int(copy > 0)


def _one_thread():
    import cv2
    import torch

    cv2.setNumThreads(1)
    torch.set_num_threads(1)


def _write_shard(folder: Path, name: str, blobs: list[bytes], **columns):
    import numpy as np

    folder.mkdir(parents=True, exist_ok=True)
    lengths = np.array([len(b) for b in blobs], dtype="int64")
    with open(folder / f"{name}.bin", "wb") as handle:
        for blob in blobs:
            handle.write(blob)
    np.savez(folder / f"{name}.npz", offsets=np.cumsum(lengths) - lengths, lengths=lengths,
             **{k: np.array(v) for k, v in columns.items()})


@app.function(image=image, cpu=4, memory=4096, timeout=2 * 3600, volumes={DATA: volume})
def render_shard(split: str, shard: int, n_shards: int, out: str = "enc", n_aug: int = 2, limit: int = 0) -> dict:
    from multiprocessing import Pool

    t0 = time.time()
    items = _retailer_items(split, n_aug)
    total = len(items)
    if limit:
        items = items[:: max(1, total // limit)][:limit]
    chunk = items[len(items) * shard // n_shards: len(items) * (shard + 1) // n_shards]
    with Pool(8, initializer=_one_thread) as pool:
        rows = pool.map(_render_one, [(split, item) for item in chunk], chunksize=8)
    blobs, keys, labels, views, augs = zip(*rows)
    _write_shard(Path(f"{DATA}/{out}/images"), f"{split}_{shard:02d}", list(blobs),
                 keys=keys, labels=labels, views=views, augs=augs)
    volume.commit()
    return {"split": split, "shard": shard, "rows": len(rows), "of": total,
            "mb": round(sum(map(len, blobs)) / 1e6), "seconds": round(time.time() - t0, 1)}


@app.function(image=image, gpu="L4", cpu=4, memory=16384, timeout=2 * 3600, volumes={DATA: volume}, secrets=[hf_secret])
def render_real(out: str = "enc", limit: int = 0) -> dict:
    """full/crop/aligned/dial of every real photo, exactly as modal_improve.eval_real builds them."""
    from PIL import Image, ImageOps

    from src.detection.watch_cropper import crop_watch_stages

    t0 = time.time()
    index = _class_index()
    files = sorted(p for p in Path(f"{DATA}/real").glob("*/*.jpg") if p.parent.name in index)
    if limit:
        files = files[:: max(1, len(files) // limit)][:limit]
    blobs, keys, names, labels, views, detected = [], [], [], [], [], []
    for n, path in enumerate(files):
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        _, info, stages = crop_watch_stages(img)
        found = info.get("reason") != "no_watch_detected"
        four = [img, stages.get("crop", img), stages.get("aligned", img), stages.get("dial", img)] if found else [img] * 4
        for v, view in enumerate(four):
            blobs.append(_jpeg(view))
            keys.append(f"real/{path.parent.name}/{path.stem}")
            names.append(f"{path.parent.name}/{path.name}")
            labels.append(index[path.parent.name])
            views.append(v)
            detected.append(found)
        if n % 50 == 0:
            print(f"{n}/{len(files)}", flush=True)
    _write_shard(Path(f"{DATA}/{out}/images"), "real_00", blobs,
                 keys=keys, files=names, labels=labels, views=views, augs=[0] * len(keys), detected=detected)
    volume.commit()
    return {"split": "real", "photos": len(files), "detected": int(sum(detected) // 4), "seconds": round(time.time() - t0, 1)}


# ----------------------------------------------------------------------------------------------------------- embed


def _load_tower(tag: str, source: str | None = None):
    """The image tower only, as a module mapping normalised pixels to the (not yet L2-normalised) embedding."""
    import torch

    repo, kind, size, stats, _ = MODELS[tag]
    source = source or repo

    class Tower(torch.nn.Module):
        def __init__(self, net):
            super().__init__()
            self.net = net

        def forward(self, x):
            if kind == "clip":
                return self.net(pixel_values=x).image_embeds
            if kind == "siglip":
                return self.net(pixel_values=x).pooler_output
            if kind == "dinov2":
                return self.net(pixel_values=x).last_hidden_state[:, 0]
            return self.net(x)

    if kind == "clip":
        from transformers import CLIPVisionModelWithProjection

        net = CLIPVisionModelWithProjection.from_pretrained(source, dtype=torch.float32)
    elif kind == "siglip":
        from transformers import SiglipVisionModel

        net = SiglipVisionModel.from_pretrained(source, dtype=torch.float32)
    elif kind == "dinov2":
        from transformers import Dinov2Model

        net = Dinov2Model.from_pretrained(source, dtype=torch.float32)
    else:
        import open_clip

        model, _, _ = open_clip.create_model_and_transforms(f"hf-hub:{repo}")
        stats = (tuple(model.visual.image_mean), tuple(model.visual.image_std)) if getattr(
            model.visual, "image_mean", None) else (tuple(open_clip.get_model_preprocess_cfg(model)["mean"]),
                                                    tuple(open_clip.get_model_preprocess_cfg(model)["std"]))
        net = model.visual
    return Tower(net).eval(), size, stats


class _Shard:
    """Decode and resize the rendered JPEGs of one shard (plain square bicubic resize, no centre crop)."""

    def __init__(self, path: str, offsets, lengths, size: int):
        self.path, self.offsets, self.lengths, self.size = path, offsets, lengths, size

    def __len__(self):
        return len(self.offsets)

    def __getitem__(self, i):
        import io

        import numpy as np
        import torch
        from PIL import Image

        with open(self.path, "rb") as handle:
            handle.seek(int(self.offsets[i]))
            blob = handle.read(int(self.lengths[i]))
        img = Image.open(io.BytesIO(blob)).convert("RGB").resize((self.size, self.size), Image.BICUBIC)
        return torch.from_numpy(np.array(img)).permute(2, 0, 1)


@app.function(image=image, gpu="L4", cpu=4, memory=8192, timeout=3 * 3600, volumes={DATA: volume}, secrets=[hf_secret])
def embed_model(tag: str, out: str = "enc") -> dict:
    import shutil

    import numpy as np
    import torch
    from torch.utils.data import DataLoader

    t0 = time.time()
    volume.reload()
    local = Path("/tmp/images")
    shutil.copytree(f"{DATA}/{out}/images", local, dirs_exist_ok=True)
    copied = time.time() - t0
    tower, size, (mean, std) = _load_tower(tag)
    tower = tower.to("cuda").half()
    mean_t = torch.tensor(mean, device="cuda").view(1, 3, 1, 1)
    std_t = torch.tensor(std, device="cuda").view(1, 3, 1, 1)
    batch_size = MODELS[tag][4]
    features = Path(f"{DATA}/{out}/features")
    features.mkdir(parents=True, exist_ok=True)
    report = {"tag": tag, "mean": mean, "std": std, "copy_s": round(copied, 1), "images": 0}
    for split in (*SPLITS, "real"):
        shards = sorted(local.glob(f"{split}_*.npz"))
        if not shards:
            continue
        feats, meta = [], {}
        t1 = time.time()
        for shard in shards:
            idx = np.load(shard)
            data = _Shard(str(shard.with_suffix(".bin")), idx["offsets"], idx["lengths"], size)
            with torch.inference_mode():
                for x in DataLoader(data, batch_size=batch_size, num_workers=8, pin_memory=True):
                    x = (x.to("cuda", non_blocking=True).float() / 255 - mean_t) / std_t
                    f = tower(x.half()).float()
                    feats.append((f / f.norm(dim=-1, keepdim=True)).cpu().numpy().astype("float16"))
            for key in idx.files:
                if key not in ("offsets", "lengths"):
                    meta.setdefault(key, []).append(idx[key])
            print(tag, shard.stem, f"{sum(len(f) for f in feats)} images {time.time() - t1:.0f}s", flush=True)
        feats = np.concatenate(feats)
        meta = {k: np.concatenate(v) for k, v in meta.items()}
        assert np.isfinite(feats).all(), f"{tag} {split}: non-finite features"
        if split == "real":
            n = len(feats) // 4
            assert (meta["views"].reshape(n, 4) == np.arange(4)).all()
            np.savez(features / f"{tag}_real.npz", files=meta["files"][::4], labels=meta["labels"][::4],
                     detected=meta["detected"][::4], keys=meta["keys"][::4], emb=feats.reshape(n, 4, -1))
        else:
            np.savez(features / f"{tag}_{split}.npz", feats=feats, labels=meta["labels"], views=meta["views"],
                     augs=meta["augs"], keys=meta["keys"])
        report["images"] += len(feats)
        report[f"{split}_s"] = round(time.time() - t1, 1)
        report["dim"] = int(feats.shape[-1])
        volume.commit()
    report["seconds"] = round(time.time() - t0, 1)
    print(report, flush=True)
    return report


@app.function(image=image, gpu="L4", cpu=4, memory=12288, timeout=1800, secrets=[hf_secret])
def check_towers() -> dict:
    """Vision-only classes must give the same embedding as the full model's get_image_features."""
    import torch
    from transformers import AutoModel

    out = {}
    for tag in ("clip-b16", "siglip2-b16-256"):
        repo, _, size, _, _ = MODELS[tag]
        x = torch.rand(2, 3, size, size)
        full = AutoModel.from_pretrained(repo, dtype=torch.float32).eval()
        tower, _, _ = _load_tower(tag)
        with torch.no_grad():
            want = full.get_image_features(pixel_values=x)
            if not isinstance(want, torch.Tensor):
                want = want.pooler_output
            out[tag] = float((tower(x) - want).abs().max())
    out["licences"] = json.loads(Path("/opt/enc/licences.json").read_text())
    return out


# ------------------------------------------------------------------------------------------------------- CPU bench


@app.function(image=image, cpu=4, memory=12288, timeout=3600, secrets=[hf_secret])
def bench_cpu(tag: str, onnx: bool = False, runs: int = 10) -> dict:
    """Image-tower load time, size and median CPU latency for 1 image and for 3 views, on 4 cores."""
    import copy
    import statistics
    import tempfile

    import numpy as np
    import torch

    t_start = time.time()
    torch.set_num_threads(4)
    kind = MODELS[tag][1]
    work = Path(tempfile.mkdtemp())

    # save the image tower alone, then time loading just that
    tower, size, _ = _load_tower(tag)
    if kind == "open_clip":
        weights = work / "tower.pt"
        torch.save(tower.net.state_dict(), weights)
        skeleton = copy.deepcopy(tower.net).to("meta")
        loads = []
        for _ in range(2):
            t0 = time.perf_counter()
            skeleton.load_state_dict(torch.load(weights, weights_only=True), assign=True)
            loads.append(time.perf_counter() - t0)
        size_mb = weights.stat().st_size / 1e6
    else:
        tower.net.save_pretrained(work / "tower")
        loads = []
        for _ in range(2):
            t0 = time.perf_counter()
            tower, size, _ = _load_tower(tag, str(work / "tower"))
            loads.append(time.perf_counter() - t0)
        size_mb = sum(p.stat().st_size for p in (work / "tower").glob("*.safetensors")) / 1e6

    def timed(fn, batch):
        x = torch.rand(batch, 3, size, size)
        for _ in range(2):
            fn(x)
        times = []
        for _ in range(runs):
            t0 = time.perf_counter()
            fn(x)
            times.append((time.perf_counter() - t0) * 1000)
        return round(statistics.median(times), 1)

    with torch.inference_mode():
        out = {
            "tag": tag, "input": size, "threads": torch.get_num_threads(),
            "params_m": round(sum(p.numel() for p in tower.parameters()) / 1e6, 1),
            "weights_mb": round(size_mb, 1),
            "load_first_s": round(loads[0], 2), "load_repeat_s": round(loads[1], 2),
            "torch_ms_1": timed(tower, 1), "torch_ms_3": timed(tower, 3),
        }
        reference = tower(torch.linspace(-1, 1, 3 * size * size).reshape(1, 3, size, size)).numpy()

    if onnx:
        try:
            import onnxruntime as ort

            path = work / "tower.onnx"
            torch.onnx.export(tower, torch.rand(1, 3, size, size), str(path), input_names=["x"], output_names=["emb"],
                              dynamic_axes={"x": {0: "n"}, "emb": {0: "n"}}, opset_version=17, dynamo=False)
            options = ort.SessionOptions()
            options.intra_op_num_threads = 4
            options.inter_op_num_threads = 1
            loads = []
            for _ in range(2):
                t0 = time.perf_counter()
                session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
                loads.append(time.perf_counter() - t0)
            probe = torch.linspace(-1, 1, 3 * size * size).reshape(1, 3, size, size).numpy().astype("float32")
            got = session.run(None, {"x": probe})[0]
            cosine = float((got * reference).sum() / (np.linalg.norm(got) * np.linalg.norm(reference)))
            run = lambda x: session.run(None, {"x": x.numpy()})  # noqa: E731
            out.update(onnx_mb=round(sum(p.stat().st_size for p in work.glob("*") if p.is_file() and p.suffix != ".pt") / 1e6, 1),
                       onnx_load_first_s=round(loads[0], 2), onnx_load_repeat_s=round(loads[1], 2),
                       onnx_ms_1=timed(run, 1), onnx_ms_3=timed(run, 3), onnx_cosine_vs_torch=round(cosine, 5))
        except Exception as exc:
            out["onnx_error"] = f"{type(exc).__name__}: {exc}"[:300]
    out["seconds"] = round(time.time() - t_start, 1)
    print(out, flush=True)
    return out


# ------------------------------------------------------------------------------------------------------ entrypoints


def _log(name: str, payload):
    """Keep job reports (timings, for the cost estimate) next to the downloaded features."""
    path = APP_ROOT / "features_out/enc"
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{name}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


@app.local_entrypoint()
def smoke():
    """A few images through every step, to check the code and measure speed before the full run."""
    print(check_towers.remote())
    reports = [render_shard.remote(split, 0, 1, "enc_smoke", 2, 3000 if split == "train" else 100) for split in SPLITS]
    reports.append(render_real.remote("enc_smoke", 8))
    reports += list(embed_model.map(list(MODELS), kwargs={"out": "enc_smoke"}))
    _log("smoke", reports)


@app.local_entrypoint()
def render(train_shards: int = 8):
    jobs = [("train", i, train_shards) for i in range(train_shards)] + [("val", 0, 1), ("test", 0, 1)]
    real_call = render_real.spawn()
    reports = list(render_shard.starmap(jobs))
    reports.append(real_call.get())
    _log("render", reports)


@app.local_entrypoint()
def embed(models: str = ""):
    tags = models.split(",") if models else list(MODELS)
    _log("embed_" + "_".join(tags) if models else "embed", list(embed_model.map(tags)))


@app.local_entrypoint()
def bench(onnx: str = "", models: str = ""):
    tags = models.split(",") if models else list(MODELS)
    chosen = set(onnx.split(",")) if onnx else set()
    # one at a time, so containers do not share a host's cores while being timed
    _log("bench", [bench_cpu.remote(tag, tag in chosen) for tag in tags])


@app.local_entrypoint()
def licences():
    _log("licences", check_towers.remote()["licences"])
