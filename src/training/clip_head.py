"""Linear family head on saved image embeddings: training, prediction and photographer-grouped cross-validation."""
import math
from pathlib import Path

import numpy as np
import torch


def class_weights(labels: np.ndarray, num_classes: int, power: float = 0.5) -> torch.Tensor:
    counts = np.bincount(labels, minlength=num_classes).astype("float64")
    weights = (1.0 / np.maximum(counts, 1.0)) ** power
    return torch.tensor(weights / weights.mean(), dtype=torch.float32)


def train_head(x: np.ndarray, y: np.ndarray, num_classes: int, weight_decay: float, epochs: int = 300, scale: float = 30.0):
    """Linear head on L2-normalised features. Logits = scale * (x W^T + b)."""
    torch.manual_seed(0)
    xt = torch.tensor(x, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.long)
    head = torch.nn.Linear(x.shape[1], num_classes)
    optimizer = torch.optim.AdamW(head.parameters(), lr=3e-3, weight_decay=weight_decay)
    loss_fn = torch.nn.CrossEntropyLoss(weight=class_weights(y, num_classes), label_smoothing=0.05)
    for epoch in range(epochs):
        permutation = torch.randperm(len(xt))
        for start in range(0, len(xt), 4096):
            idx = permutation[start:start + 4096]
            optimizer.zero_grad()
            loss = loss_fn(scale * head(xt[idx]), yt[idx])
            loss.backward()
            optimizer.step()
    return head, scale


def predict(head, scale: float, x: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        return torch.softmax(scale * head(torch.tensor(x, dtype=torch.float32)), dim=1).numpy()


def wilson(correct: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = correct / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return centre - margin, centre + margin


def creator_groups(files) -> np.ndarray:
    """Creator of each real photo (from the collector manifests), so cross-validation never splits one photographer."""
    import csv
    import os

    creator = {}
    for manifest, column in ((Path("data/realworld/manifest.csv"), "creator"), (Path("data/commons/manifest.csv"), "author"),
                       (Path("data/landdweller_final/manifest.csv"), "creator")):
        if manifest.exists():
            for row in csv.DictReader(manifest.open(encoding="utf-8")):
                creator[os.path.basename(row["file"])] = row[column]
    return np.array([creator.get(os.path.basename(f), "unknown") for f in files])


def with_real(x, y, emb, labels, weight: int, class_weight: dict | None = None):
    """Add real photos (full, crop and dial views) to the training features, repeated `weight` times.
    class_weight {label: times} overrides the weight for some classes (families with many real photos need fewer repeats)."""
    xs_all, ys_all = [x], [y]
    for cls in sorted(set(labels.tolist())):
        sel = labels == cls
        times = (class_weight or {}).get(cls, weight)
        xs = np.concatenate([emb[sel][:, v] for v in (0, 1, 3)])
        ys = np.concatenate([labels[sel]] * 3)
        xs_all += [xs] * times
        ys_all += [ys] * times
    return np.concatenate(xs_all), np.concatenate(ys_all)


def grouped_cv(xtr, ytr, emb, labels, groups, names, weight: int, folds: int = 5, epochs: int = 60, class_weight: dict | None = None) -> dict:
    """Held-out accuracy when real photos are added to training. Folds are split by creator."""
    unique = sorted(set(groups))
    np.random.default_rng(0).shuffle(unique)
    fold_of = {g: i % folds for i, g in enumerate(unique)}
    fold = np.array([fold_of[g] for g in groups])
    correct = np.zeros(len(labels), dtype=bool)
    for k in range(folds):
        train, test = fold != k, fold == k
        x, y = (xtr, ytr) if weight == 0 else with_real(xtr, ytr, emb[train], labels[train], weight, class_weight)
        head, scale = train_head(x, y, len(names), 0.1, epochs=epochs)
        correct[test] = predict(head, scale, emb[test][:, 3]).argmax(axis=1) == labels[test]
    low, high = wilson(int(correct.sum()), len(correct))
    return {"weight": weight, "acc": round(float(correct.mean()), 3), "ci95": [round(low, 3), round(high, 3)],
            "per_family": {names[c]: round(float(correct[labels == c].mean()), 2) for c in sorted(set(labels.tolist()))}}
