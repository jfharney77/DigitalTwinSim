"""Catalog and use cases: ids resolve, and every outcome is the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import best, cost_per_work
from app.menu import MENU
from app.models import Assumptions
from app.usecases import LICENCES, USE_CASES

REGION_IDS = {r.id for r in ANATOMY.regions}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist_and_every_region_is_in_some_category():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id
    assert {r for c in CATALOG for r in c.region_ids} == REGION_IDS


def test_the_processor_category_lists_all_eighteen():
    cpus = next(c for c in CATALOG if c.id == "processor")
    assert [o.id for o in cpus.options] == [c.id for c in MENU]


def test_use_case_items_name_catalog_options():
    for uc in USE_CASES:
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)


def test_use_case_outcomes_are_the_engines_answer_at_their_licence():
    a = Assumptions()
    for uc in USE_CASES:
        licence = LICENCES[uc.id]
        assert uc.licence_per_core_year == licence
        w = best(licence, a)
        assert uc.config[0].option_id == w.id
        assert any(w.model in o.value for o in uc.outcomes)
        assert any(f"${cost_per_work(w, licence, a):,.2f}" == o.value for o in uc.outcomes)
        assert any("illustrative" in o.label for o in uc.outcomes)


def test_the_three_use_cases_pick_three_different_processors():
    assert [uc.config[0].option_id for uc in USE_CASES] == ["9845", "9655p", "9575f"]
