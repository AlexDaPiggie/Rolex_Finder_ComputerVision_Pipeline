"""
Family and variant answers from SigLIP2 image embeddings. numpy only.

- Score of a variant = similarity to its reference vector (the mean of its retailer photos), or its average similarity
  to its gallery photos when it has no retailer photos,
  partly to its closest gallery photos, +
  how likely a linear head finds its family (head probabilities averaged over the whole photo and a centre crop).
- Family = the family of the best-scoring variant, so the headline and the variants listed under it cannot disagree.
  A family with no variant photos (Sky-Dweller) has one family reference vector instead.
- Reference photos match the named dial where specified, then rank by similarity to the visitor's photo.
- Likely references, dial color and nickname come from a search over all retailer photos (references.py).
- Watch check: the photo must be closer to a "watch" sentence than to a "not a watch" sentence.

The numbers come from models/siglip_head.npz (src/training/siglip_head.py).
"""
import json
from pathlib import Path

import numpy as np

from src.config import get_settings
from src.engines.common.summary import CLOSEST_NOTE, variant_status
from src.engines.fast.references import SHOWN_REFERENCES, ReferenceSearch, nickname

TOP_VARIANTS = 3
LISTED_VARIANTS = 10
# Part of a variant's similarity comes from its closest gallery photos, which helps variants known from few photos
# (experiments/scripts/gallery_rank.py: better or equal on every test set; a larger weight hurt).
GALLERY_WEIGHT, GALLERY_NEAREST = 0.25, 3
# Gallery photos named "x_..." belong to a bright-dial variant: they join its reference and gallery only when the
# visitor's photo passes the dial-colour check (experiments/scripts/stella.py).
CHECKED_PREFIX = "x_"
# Very rare variants that look like a common one except for small dial print, which the image model cannot read.
# They stay in the list but are never put first.
NEVER_FIRST = (
    "submariner_comex",
    "sea_dweller_comex",
    "sea_dweller_oman_khanjar",
    "president_khanjar",
    "op_tiffany_stamped",
)
REFERENCE_MATCHES = get_settings().assets_dir / "referencePhotoMatches.json"


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def family_probabilities(embeddings: np.ndarray, weight: np.ndarray, bias: np.ndarray, scale: float) -> np.ndarray:
    """embeddings (views, dim) -> one probability per family, averaged over the views."""
    return softmax(scale * (embeddings @ weight.T + bias)).mean(axis=0)


def family_scores(scores: np.ndarray, family_of_score: np.ndarray, n_families: int, temperature: float) -> np.ndarray:
    """One probability per family: each family counts as its best score. Families without a score get 0."""
    best = np.full(n_families, -np.inf)
    np.maximum.at(best, family_of_score, scores)
    return softmax(best / temperature)


def variant_scores(query: np.ndarray, prototypes: np.ndarray, family_of_prototype: np.ndarray,
                   family_probs: np.ndarray, sim_scale: float, family_weight: float) -> np.ndarray:
    return sim_scale * (prototypes @ query) + family_weight * np.log(family_probs[family_of_prototype] + 1e-6)


def demote_rare(ids: list[str], order: np.ndarray) -> np.ndarray:
    """order: indices into ids, best first. Move the best ordinary variant ahead of any NEVER_FIRST ones."""
    order = list(order)
    first = next((n for n, i in enumerate(order) if ids[i] not in NEVER_FIRST), 0)
    order.insert(0, order.pop(first))
    return np.array(order)


def watch_margin(query: np.ndarray, watch_text: np.ndarray, other_text: np.ndarray) -> float:
    return float((watch_text @ query).max() - (other_text @ query).max())


class Identifier:
    def __init__(self, head_path: Path, catalog_path: Path, gallery_path: Path | None = None,
                 reference_path: Path | None = None,
                 colour_path: Path | None = None,
                 search_path: Path | None = None):
        data = np.load(head_path, allow_pickle=False)
        self.names = [str(n) for n in data["names"]]
        self.weight, self.bias, self.scale = data["weight"], data["bias"], float(data["scale"])
        self.prototype_ids = [str(i) for i in data["prototype_ids"]]
        self.prototypes = data["prototypes"]
        # variants whose reference vector is one site photo, not an average of retailer photos
        self.single_photo = set(data["single_photo_ids"].tolist()) if "single_photo_ids" in data.files else set()
        self.text = dict(zip((str(i) for i in data["text_ids"]), data["text_emb"]))
        self.watch_text, self.other_text = data["watch_text"], data["other_text"]
        self.watch_threshold = float(data["watch_threshold"])
        self.sim_scale, self.family_weight = float(data["sim_scale"]), float(data["family_weight"])
        self.temperature = float(data["temperature"])
        self.extra_families = [str(n) for n in data["family_reference_names"]]
        self.extra_vectors = data["family_references"]
        self.search = ReferenceSearch(search_path) if search_path and Path(search_path).exists() else None
        self.gallery = {}
        if gallery_path and Path(gallery_path).exists():
            with np.load(gallery_path, allow_pickle=False) as file:
                g = {key: file[key] for key in file.files}  # read once: each access to an npz reads the file again
            for variant in set(g["variant"]):
                rows = np.flatnonzero(g["variant"] == variant)
                photos = [{"file": str(g["path"][i]), "page": str(g["page"][i]), "credit": str(g["credit"][i])} for i in rows]
                self.gallery[str(variant)] = (g["emb"][rows].astype("float32"), photos)
        self.colour = None
        if colour_path and Path(colour_path).exists():
            with np.load(colour_path, allow_pickle=False) as file:
                self.colour = file["bright"], file["plain"]
        self.references = {}  # (variant, reference number) -> (vectors, photos)
        confirmed = json.loads(REFERENCE_MATCHES.read_text(encoding="utf-8"))
        self.reference_fallbacks = {
            (variant, ref): photos[0]
            for variant, refs in confirmed.items()
            for ref, photos in refs.items()
            if photos
        }
        if reference_path and Path(reference_path).exists():
            with np.load(reference_path, allow_pickle=False) as file:
                r = {key: file[key] for key in file.files}
            keys = [(str(v), str(n)) for v, n in zip(r["variant"], r["ref"])]
            for key in dict.fromkeys(keys):
                variant, reference = key
                rows = [i for i, k in enumerate(keys) if k == key]
                approved = None
                if variant in confirmed:
                    approved = {p["file"]: p for p in confirmed[variant].get(reference, [])
                                if p.get("file") and not p.get("gallery")}
                    rows = [i for i in rows if str(r["path"][i]) in approved]
                if not rows:
                    continue
                photos = [approved[str(r["path"][i])] if approved is not None else {
                    "file": str(r["path"][i]), "page": str(r["page"][i]), "credit": "Photo: swisswatchexpo.com",
                } for i in rows]
                self.references[key] = (r["emb"][rows].astype("float32"), photos)
        for variant, refs in confirmed.items():
            if variant not in self.gallery:
                continue
            vectors, photos = self.gallery[variant]
            photo_rows = {photo["file"]: i for i, photo in enumerate(photos)}
            for reference, choices in refs.items():
                curated = [p for p in choices if p.get("gallery") == "variant" and p["file"] in photo_rows]
                if curated:
                    selected = vectors[[photo_rows[p["file"]] for p in curated]]
                    existing = self.references.get((variant, reference))
                    if existing:
                        selected = np.concatenate((selected, existing[0]))
                        curated += existing[1]
                    self.references[variant, reference] = (selected, curated)

        catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
        self.variants = {v["id"]: dict(v, family=family) for family, items in catalog.items() for v in items}
        self.prototype_family = np.array([self.names.index(self.variants[i]["family"]) for i in self.prototype_ids])

    def is_watch(self, query: np.ndarray) -> bool:
        return watch_margin(query, self.watch_text, self.other_text) >= self.watch_threshold

    def bright_dial(self, query: np.ndarray) -> bool:
        return self.colour is not None and watch_margin(query, *self.colour) >= 0

    def similarities(self, query: np.ndarray) -> np.ndarray:
        """Similarity to each variant: its reference vector, blended with its closest gallery photos."""
        bright = self.bright_dial(query)
        reference = self.prototypes @ query
        galleries = {}
        for n, variant in enumerate(self.prototype_ids):
            if variant not in self.gallery:
                continue
            vectors, photos = self.gallery[variant]
            checked = np.array([p["file"].split("/")[-1].startswith(CHECKED_PREFIX) for p in photos])
            if checked.any() and bright:
                vector = np.concatenate([self.prototypes[n : n + 1], vectors[checked]]).mean(axis=0)
                reference[n] = vector @ query / np.linalg.norm(vector)
            else:
                vectors = vectors[~checked]
                # One casual photo often looks closer to a visitor's photo than a studio average does, and won too
                # often. The average similarity to several photos is comparable with the other variants.
                if variant in self.single_photo and len(vectors):
                    reference[n] = (vectors @ query).mean()
            if len(vectors):
                galleries[n] = vectors
        nearest = reference.copy()
        for n, vectors in galleries.items():
            nearest[n] = np.sort(vectors @ query)[-GALLERY_NEAREST:].mean()
        # single photos sit on a different level from averaged references, so shift them back onto it
        nearest -= (nearest - reference).mean()
        return (1 - GALLERY_WEIGHT) * reference + GALLERY_WEIGHT * nearest

    def _scores(self, query: np.ndarray, probs: np.ndarray):
        """(variant ids, their scores, one probability per family)."""
        ids = list(self.prototype_ids)
        scores = list(self.sim_scale * self.similarities(query)
                      + self.family_weight * np.log(probs[self.prototype_family] + 1e-6))
        for name, vector in zip(self.extra_families, self.extra_vectors):
            members = [i for i, v in self.variants.items() if v["family"] == name and i in self.text]
            if not members:
                continue
            base = self.sim_scale * float(vector @ query) + self.family_weight * np.log(probs[self.names.index(name)] + 1e-6)
            text = np.array([self.text[i] @ query for i in members])
            ids += members  # the family counts once; the written descriptions only decide the order inside it
            scores += list(base + self.sim_scale * (text - text.max()))
        scores = np.array(scores)
        family = np.array([self.names.index(self.variants[i]["family"]) for i in ids])
        return ids, scores, family_scores(scores, family, len(self.names), self.temperature)

    def rank(self, query: np.ndarray, probs: np.ndarray):
        """(family, family probabilities, that family's variant ids best first, their probabilities, rare moved down)."""
        ids, scores, family_probs = self._scores(query, probs)
        predicted = self.names[int(family_probs.argmax())]
        members = [n for n, i in enumerate(ids) if self.variants[i]["family"] == predicted]
        ids, p = [ids[n] for n in members], softmax(scores[members])
        by_score = np.argsort(-p, kind="stable")
        order = demote_rare(ids, by_score)
        return predicted, family_probs, [ids[i] for i in order], p[order], bool(order[0] != by_score[0])

    def order_references(self, variant_id: str, query: np.ndarray) -> list[dict]:
        """Rank embedded photos by similarity, followed by confirmed display photos and refs without photos."""
        with_photo, fallback, without = [], [], []
        for reference in self.variants[variant_id].get("reference_examples", []):
            key = (variant_id, reference)
            found = self.references.get(key)
            if found is None:
                photo = self.reference_fallbacks.get(key)
                (fallback if photo else without).append({"ref": reference, "photo": photo})
                continue
            vectors, photos = found
            sims = vectors @ query
            best = int(sims.argmax())
            with_photo.append((float(sims[best]), {"ref": reference, "photo": photos[best]}))
        return [item for _, item in sorted(with_photo, key=lambda pair: -pair[0])] + fallback + without

    def _entry(self, variant_id: str, score: float, query: np.ndarray) -> dict:
        v = self.variants[variant_id]
        references = self.order_references(variant_id, query)
        entry = {"id": variant_id, "display_name": v["display_name"], "score": float(score),
                 "reference_examples": [item["ref"] for item in references], "references": references}
        if variant_id in self.gallery:
            vectors, photos = self.gallery[variant_id]
            entry["photo"] = photos[int((vectors @ query).argmax())]
        return entry

    def likely_references(self, query: np.ndarray, probs: np.ndarray, hidden: np.ndarray | None = None) -> dict:
        """Closest references of the winning family, dial color and nickname. hidden: search photos to leave out."""
        family, _, ranked, _, _ = self.rank(query, probs)
        if self.search.covers(family):
            references = self.search.rank(query, family, hidden)
        else:  # no labelled photos (Sky-Dweller, Land-Dweller): the catalog's references, best variant first
            unique = {}
            for item in (item for variant in ranked for item in self.order_references(variant, query)):
                unique.setdefault(item["ref"], dict(item, family=family))
            references = list(unique.values())
        color = self.search.dial_color(query)
        ids, scores, _ = self._scores(query, probs)
        name = nickname(references[0]["ref"], ids, scores, self.variants, color) if references else None
        if name is None and references:
            name = self.search.dial_nickname(query, references[0]["family"], color, hidden)
        return {"family": references[0]["family"] if references else family, "nickname": name,
                "dial_color": color, "references": references}

    def identify(self, embeddings: np.ndarray) -> dict:
        """embeddings (views, dim) of one photo, whole photo first. Same fields as the old /predict answer."""
        probs = family_probabilities(embeddings, self.weight, self.bias, self.scale)
        query = embeddings.mean(axis=0)
        query = query / np.linalg.norm(query)
        predicted, family_probs, ids, p, demoted = self.rank(query, probs)
        order = np.argsort(-family_probs, kind="stable")
        candidates = [self._entry(i, s, query) for i, s in zip(ids[:TOP_VARIANTS], p)]
        status, note = variant_status(p[0], p[1] if len(p) > 1 else 0.0)
        if demoted:
            status, note = "closest_known_matches", CLOSEST_NOTE
        result = {
            "predicted_class": predicted,
            "confidence": float(family_probs[order[0]]),
            "probabilities": {self.names[i]: float(family_probs[i]) for i in order},
            "variant_status": status,
            "variant_note": note,
            "variant_candidates": candidates,
            "variant_scores": [dict(self._entry(i, s, query), description=str(self.variants[i]["clip_text"]))
                               for i, s in zip(ids[:LISTED_VARIANTS], p)],
        }
        if self.search:
            likely = self.likely_references(query, probs)
            result["likely"] = dict(likely, references=likely["references"][:SHOWN_REFERENCES])
        return result

    def no_watch(self) -> dict:
        blank = {"id": "None", "display_name": "None", "score": 0.0, "reference_examples": None}
        return {
            "predicted_class": "No Watch Detected",
            "confidence": 0.0,
            "probabilities": {name: 0.0 for name in self.names},
            "variant_note": "No watch was detected in the image. Please upload an image that clearly shows a watch",
            "variant_candidates": [dict(blank) for _ in range(TOP_VARIANTS)],
        }
