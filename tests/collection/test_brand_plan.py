import pytest

from src.collection.brand_plan import plan_quotas


def test_quotas_sum_and_order():
    quotas = plan_quotas({"Rolex": 500, "Omega": 300, "Seiko": 200}, 1000)
    assert list(quotas) == ["Rolex", "Omega", "Seiko"]
    assert sum(quotas.values()) <= 1000
    assert quotas["Rolex"] > quotas["Omega"] > quotas["Seiko"]


def test_small_brand_gets_minimum():
    quotas = plan_quotas({"Rolex": 100000, "Tiny": 1, "Empty": 0}, 1000, min_per_reference=3)
    assert quotas["Tiny"] >= 3
    assert "Empty" not in quotas
    assert sum(quotas.values()) <= 1000


def test_total_too_small_for_minimums_is_rejected():
    with pytest.raises(ValueError):
        plan_quotas({"A": 1, "B": 1}, 5, min_per_reference=3)
