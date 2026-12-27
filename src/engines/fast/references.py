"""
Reference number, dial color and nickname of a watch, by comparing its photo with every labelled retailer photo.

- A reference scores as its single closest photo. References are told apart by their digits first, because many
  retailer titles leave out the letters; the letters (LN, LV) then come from the closest photos that do have them.
- Only references of the family already found are listed, so the headline and the references cannot disagree.
- Dial color: one linear layer on the image vector, trained on the colors in retailer titles.
- Nickname: from the catalog variant that lists the reference, only when the dial color fits it too. Dials that
  share a reference with plain ones (Palm, Tiffany) are named when the closest photos are described that way.

The data comes from models/reference_search.npz (src/training/reference_search.py).
Accuracy: src/evaluation/reference_accuracy.py.
"""
import re
from pathlib import Path

import numpy as np

SHOWN_REFERENCES = 3
# The letters are taken from this many closest photos of the same number; if none has them, only the number is shown.
LETTER_PHOTOS = 5
CREDIT = "Photo: swisswatchexpo.com"
# Our photo labels keep the Oyster Perpetual Date apart, but the family head does not know it.
SHARED_FAMILIES = {"date": ("datejust", "oyster_perpetual")}

NICKNAMES = {"daytona_panda": "Panda", "daytona_john_mayer": "John Mayer", "daytona_rainbow": "Rainbow",
             "explorer_ii_polar": "Polar", "explorer_ii_steve_mcqueen": "Steve McQueen", "gmt_fat_lady": "Coke",
             "gmt_pepsi": "Pepsi", "gmt_batman_batgirl": "Batman", "gmt_sprite": "Sprite", "gmt_root_beer": "Root Beer",
             "gmt_bruce_wayne": "Bruce Wayne", "datejust_wimbledon": "Wimbledon", "deepsea_james_cameron": "James Cameron",
             "submariner_kermit_starbucks": "Starbucks", "submariner_hulk": "Hulk", "submariner_bluesy": "Bluesy",
             "submariner_smurf": "Smurf", "submariner_cookie_monster": "Cookie Monster",
             "sea_dweller_comex": "COMEX", "submariner_comex": "COMEX",
             "president_puzzle_jigsaw": "Puzzle", "president_stella": "Stella",
             "op_celebration": "Celebration", "daytona_le_mans": "Le Mans",
             "daytona_eye_of_the_tiger": "Eye of the Tiger", "daytona_leopard": "Leopard", "daytona_beach": "Beach",
             "daytona_ice_blue": "Platona", "daytona_platona_baguette": "Platona", "explorer_i_albino": "Albino",
             "gmt_meteorite_pepsi": "Meteorite Pepsi", "submariner_serti": "Serti",
             "yacht_master_haribo_sats": "Haribo", "yacht_master_falcon_eye": "Falcon's Eye",
             "turn_o_graph_yellow_gold_thunderbird": "Thunderbird"}
# One catalog variant can hold two nicknames.
REFERENCE_NICKNAMES = {"16610LV": "Kermit", "16760": "Fat Lady"}
# A nickname also has to fit the dial color shown, and some belong to certain references only.
NICKNAME_COLORS = {"Panda": {"white"}, "John Mayer": {"green"}, "Polar": {"white", "cream"}, "Wimbledon": {"grey"},
                   "James Cameron": {"blue"}, "Hulk": {"green"}, "Bluesy": {"blue"}, "Smurf": {"blue"},
                   "Cookie Monster": {"black"}, "Starbucks": {"black"}, "Kermit": {"black"}, "COMEX": {"black"},
                   "Palm": {"green", "champagne", "silver", "grey"}, "Tiffany": {"blue"}, "Celebration": {"blue"},
                   "Beach": {"green"}, "Platona": {"blue"}, "Albino": {"white", "cream", "champagne"},
                   "Meteorite Pepsi": {"silver", "cream", "grey"}, "Z-Blue": {"blue"},
                   "Serti": {"champagne", "grey", "cream", "silver"},
                   "Stella": {"red", "pink", "blue", "green", "purple"}}
NICKNAME_REFERENCES = {"Bruce Wayne": {"126710GRNR"}}
# The reference (and dial color) alone settles these, whichever variant scores best.
FIXED_NICKNAMES = {"116400GV": "Z-Blue", "116758SARU": "SARU", "116759SARU": "SARU", "126755SARU": "SARU"}
# Dials that share their references with plain ones: name -> (family, words in a photo's address, votes needed).
# The closest photos vote. Paul Newman is left out: 4 of 15 were wrong when checked, all ordinary dials.
DIAL_VOTERS = 5
DIAL_WORDS = {"Palm": ("datejust", "palm", 2), "Floral": ("datejust", "floral", 2), "Buckley": ("datejust", "buckley", 2),
              "Tiffany": ("oyster_perpetual", "tiffany|turquoise|tqbl", 2)}


def digits(reference: str) -> str:
    return re.match(r"\d+", reference)[0]


def nickname(reference: str, ids: list[str], scores: np.ndarray, variants: dict, color: str) -> str | None:
    """Nickname of the best-scoring variant that lists this reference, if the dial color allows it."""
    if reference in FIXED_NICKNAMES:
        name = FIXED_NICKNAMES[reference]
        return name if color in NICKNAME_COLORS.get(name, {color}) else None
    listed = [i for i, v in enumerate(ids) if reference in variants[v].get("reference_examples", [])]
    if not listed:
        return None
    variant = ids[max(listed, key=lambda i: scores[i])]
    name = NICKNAMES.get(variant) and REFERENCE_NICKNAMES.get(reference, NICKNAMES[variant])
    fits = color in NICKNAME_COLORS.get(name, {color}) and reference in NICKNAME_REFERENCES.get(name, {reference})
    return name if fits else None


class ReferenceSearch:
    def __init__(self, path: Path):
        with np.load(path, allow_pickle=False) as file:
            self.vectors = file["vectors"].astype("float32")
            self.names = file["names"]  # as shown: "126610LV", or "126610" when the title had no letters
            self.name_of = file["name_of"]  # photo -> name
            self.exact = file["exact"]  # name -> it is a complete reference
            self.pages = file["pages"].tobytes().decode("utf-8").split("\n")  # photo -> image address
            self.links = file["links"].tobytes().decode("utf-8").split("\n") if "links" in file else self.pages
            self.credits = [str(c) for c in file["credits"]] if "credits" in file else [CREDIT]
            self.credit_of = file["credit_of"] if "credit_of" in file else np.zeros(len(self.pages), dtype=np.uint8)
            self.color_names = [str(c) for c in file["color_names"]]
            self.color_weight, self.color_bias = file["color_weight"], file["color_bias"]
            families = file["families"]  # name -> family
        self.numbers, self.number_of = np.unique([digits(n) for n in self.names], return_inverse=True)
        self.number_of = self.number_of[self.name_of]  # photo -> number
        self.family_of = families[self.name_of]  # photo -> family
        self.says = {}  # nickname -> photos whose address names that dial
        for name, (family, words, _) in DIAL_WORDS.items():
            find = re.compile(words, re.IGNORECASE).search
            self.says[name] = np.array([f == family and bool(find(page) or find(link)) for f, page, link
                                        in zip(self.family_of, self.pages, self.links)])

    def covers(self, family: str) -> bool:
        return bool((self.family_of == family).any())

    def rank(self, query: np.ndarray, family: str, hidden: np.ndarray | None = None) -> list[dict]:
        """References of one family, closest first. hidden: photos to leave out (used by the evaluation)."""
        allowed = [family] + [f for f, hosts in SHARED_FAMILIES.items() if family in hosts]
        use = np.isin(self.family_of, allowed)
        if hidden is not None:
            use &= ~hidden
        rows = np.flatnonzero(use)
        rows = rows[np.argsort(-(self.vectors[rows] @ query), kind="stable")]
        photos: dict[int, list[int]] = {}
        for row in rows.tolist():
            photos.setdefault(int(self.number_of[row]), []).append(row)
        return [self._entry(number, own[:LETTER_PHOTOS]) for number, own in photos.items()]

    def dial_nickname(self, query: np.ndarray, family: str, color: str, hidden: np.ndarray | None = None) -> str | None:
        """Nickname of a special dial, when enough of the family's closest photos are described by it."""
        rows = np.flatnonzero(self.family_of == family if hidden is None else (self.family_of == family) & ~hidden)
        closest = rows[np.argsort(-(self.vectors[rows] @ query), kind="stable")[:DIAL_VOTERS]]
        for name, (host, _, needed) in DIAL_WORDS.items():
            if host == family and self.says[name][closest].sum() >= needed and color in NICKNAME_COLORS.get(name, {color}):
                return name
        return None

    def _entry(self, number: int, rows: list[int]) -> dict:
        row = next((r for r in rows if self.exact[self.name_of[r]]), None)
        reference = str(self.numbers[number] if row is None else self.names[self.name_of[row]])
        row = rows[0] if row is None else row
        return {"ref": reference, "family": str(self.family_of[row]),
                "photo": {"src": self.pages[row], "page": self.links[row],
                          "credit": self.credits[int(self.credit_of[row])]}}

    def dial_color(self, query: np.ndarray) -> str:
        return self.color_names[int((self.color_weight @ query + self.color_bias).argmax())]
