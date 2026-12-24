import json
from pathlib import Path

import numpy as np

from src.engines.fast.references import digits
from src.evaluation.reference_accuracy import place, rank_references, summary


def test_summary_counts_unlisted_references_as_misses():
    places = [place(["1601", "1603"], "1603"), place(["1601"], "5513"), place(["5513"], "5513")]
    assert places == [1, None, 0]
    assert summary(places, [True, False, True]) == {
        "photos": 3, "covered": 2, "top1": 1, "top3": 2, "top5": 2, "top10": 2}


def test_queries_are_unique_and_labelled():
    queries = json.loads(Path("assets/evaluation/rolex_reference_queries.json").read_text(encoding="utf-8"))
    assert len({q["sha256"] for q in queries}) == len(queries)
    assert all(q["set"] in ("real", "shop") and q["dial_color"] and digits(q["reference"]) for q in queries)


def test_hidden_photos_do_not_count():
    names = np.array([0, 0, 1, 1])
    order = rank_references(np.array([-1.0, 0.5, 0.9, -1.0]), names, np.zeros(2), 3, 0.0)
    assert order.tolist() == [1, 0]
