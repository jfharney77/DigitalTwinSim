"""Catalog and use cases: ids resolve, and every outcome is the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import evaluate
from app.rules import Build
from app.usecases import BUILDS, USE_CASES

REGION_IDS = {r.id for r in ANATOMY.regions}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id


def test_use_case_items_name_catalog_options():
    for uc in USE_CASES:
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)


def test_use_case_outcomes_are_the_engines():
    for uc in USE_CASES:
        b = Build(**uc.build.model_dump())
        assert b == BUILDS[uc.id]
        v = evaluate(b)
        assert uc.outcomes[0].value.startswith(f"{v.limit_c} °C")
