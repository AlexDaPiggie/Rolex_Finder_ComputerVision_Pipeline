"""Workflow entry points import and expose main."""
import importlib

import pytest


@pytest.mark.parametrize("module", [
    "src.collection.swisswatchexpo." + name
    for name in ("discover", "products", "batch", "recovery", "review", "visual")
] + [
    "src.evaluation." + name
    for name in ("benchmark_frame", "calibrate_watch_search", "evaluate_broad_watch_search",
                 "evaluate_swe_search", "evaluate_watch_search", "run_retailer_watch_benchmark")
] + ["src.scripts.package_watch_demo"])
def test_workflow_module_exposes_main(module):
    assert callable(importlib.import_module(module).main)
