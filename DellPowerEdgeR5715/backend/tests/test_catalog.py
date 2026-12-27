"""Catalog and use cases: ids resolve, and every outcome is the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.clocks import clock
from app.engine import BUILDS, STORY_ID, TEN_GBE_ID
from app.product import CPUS
from app.usecases import SCENARIO_OF, USE_CASES

REGION_IDS = {r.id for r in ANATOMY.regions}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist_and_every_region_is_in_exactly_one_category():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id
    listed = [r for c in CATALOG for r in c.region_ids]
    assert sorted(listed) == sorted(REGION_IDS)


def test_the_processor_category_lists_dells_four_with_the_same_times():
    cpus = next(c for c in CATALOG if c.id == "processor")
    assert [o.id for o in cpus.options] == [c.id for c in CPUS]
    for o in cpus.options:
        assert "12.1 minutes, 1.63 hours a terabyte and 6.87 days" in o.details
    assert "+$3,393.59" in cpus.options[-1].summary


def test_use_case_items_name_catalog_options():
    for uc in USE_CASES:
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)


def test_use_case_outcomes_are_the_engines_clock_for_their_scenario():
    for uc in USE_CASES:
        assert uc.scenario == SCENARIO_OF[uc.id]
        c = clock(BUILDS[uc.scenario])
        values = " | ".join(o.value for o in uc.outcomes)
        assert f"{c.ingest_minutes:g} minutes" in values and f"{c.verify_days:g} days" in values
        assert f"{c.restore_hours_per_tb:g} hours a terabyte" in values
        assert all("estimate" in o.label or o.label == "Stages the processor limits" for o in uc.outcomes)
        assert uc.outcomes[-1].value == "0"
        assert uc.config[0].option_id == "9015"


def test_the_two_use_cases_are_the_ten_and_twenty_five_gigabit_scenarios():
    assert [uc.scenario for uc in USE_CASES] == [TEN_GBE_ID, STORY_ID]
    assert "set by network" in USE_CASES[0].outcomes[0].value
    assert "set by disks-sequential" in USE_CASES[1].outcomes[0].value
