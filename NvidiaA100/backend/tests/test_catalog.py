"""Catalog and use cases: ids resolve, and every outcome is the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import run, sci
from app.usecases import REQUESTS, USE_CASES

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
        assert uc.request == REQUESTS[uc.id]
        r = run(uc.request)
        assert uc.outcomes[0].value == sci(r.fp32_error)
        assert uc.outcomes[1].value.startswith(sci(r.tf32_error))


def test_the_ratios_the_summaries_quote():
    assert round(run(REQUESTS["training"]).error_ratio, -1) == 140
    assert round(run(REQUESTS["short-sums"]).error_ratio, -2) == 1800
    assert round(run(REQUESTS["long-positive"]).error_ratio) == 5
