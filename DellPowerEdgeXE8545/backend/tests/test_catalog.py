"""Catalog and use cases: ids resolve, and every outcome is the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import evaluate
from app.rules import CPU_BY_ID, GPU_BY_ID, Build
from app.usecases import BUILDS, USE_CASES

REGION_IDS = {r.id for r in ANATOMY.regions}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id


def test_catalog_gpu_and_processor_options_are_real_ids():
    by = {c.id: [o.id for o in c.options] for c in CATALOG}
    assert set(by["gpu"]) == set(GPU_BY_ID)
    assert set(by["processor"]) <= set(CPU_BY_ID)


def test_use_case_items_name_catalog_options():
    for uc in USE_CASES:
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)


def test_use_case_outcomes_are_the_engines():
    for uc in USE_CASES:
        b = Build(**uc.build.model_dump())
        assert b == BUILDS[uc.id]
        v = evaluate(b)
        assert uc.outcomes[0].value.startswith(f"{v.ceiling_c:g} °C")
        assert uc.outcomes[2].value.startswith(f"{v.gpu_memory_gb} GB")


def test_the_three_cases_land_where_their_stories_say():
    assert evaluate(BUILDS["big-model"]).status == "in-support"
    assert evaluate(BUILDS["warm-hall"]).status == "in-support"
    assert evaluate(BUILDS["warm-hall"]._replace(gpu="80")).status == "out-of-support"
    mountain = evaluate(BUILDS["mountain-lab"])
    assert mountain.status == "out-of-support" and mountain.slope_assumed
    assert abs(mountain.ceiling_c - 25.67) < 0.01
