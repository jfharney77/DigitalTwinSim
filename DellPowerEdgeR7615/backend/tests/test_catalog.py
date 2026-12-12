"""Catalog and use cases: ids resolve, and every outcome is the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import judge
from app.usecases import BUILDS, USE_CASES
from app.rules import Build

REGION_IDS = {r.id for r in ANATOMY.regions}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id


def test_use_case_items_name_catalog_options():
    for uc in USE_CASES:
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)


def test_use_case_builds_are_their_named_builds_and_judge_cleanly():
    for uc in USE_CASES:
        assert uc.build is not None
        b = Build(**uc.build.model_dump())
        assert b == BUILDS[uc.id]
        j = judge(b)
        assert j.legal, uc.id
        assert any(f"{j.peak_bandwidth_gbs:g} GB/s" in o.value for o in uc.outcomes)


def test_paying_for_6400_buys_no_bandwidth():
    assert judge(BUILDS["pay-for-6400"]).peak_bandwidth_gbs == judge(BUILDS["page-default"]).peak_bandwidth_gbs
