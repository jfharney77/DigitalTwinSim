"""Catalog and use cases: ids resolve, and the quoted figures are the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import burst_ns, evaluate, peak_gbs
from app.product import SPEEDS_MTS
from app.usecases import BUILDS, USE_CASES

REGION_IDS = {r.id for r in ANATOMY.regions}
BY_ID = {c.id: c for c in CATALOG}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id


def test_speed_options_quote_the_engine():
    assert [int(o.id) for o in BY_ID["speed"].options] == list(SPEEDS_MTS)
    for o in BY_ID["speed"].options:
        mts = int(o.id)
        assert o.summary == f"{peak_gbs(mts):g} GB/s peak, {burst_ns(mts):g} ns a burst."
        assert ("launched" in o.details) == (mts == 4800) and ("not read" in o.details) == (mts != 4800)


def test_use_cases_resolve_and_quote_their_builds():
    for uc in USE_CASES:
        assert uc.build == BUILDS[uc.id]
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)
        v = evaluate(uc.build)
        assert any(f"{v.delivered_gbs:g} GB/s of {v.peak_gbs:g}" in o.value for o in uc.outcomes)


def test_the_three_streams_get_all_two_thirds_and_half_of_the_peak():
    assert [round(evaluate(BUILDS[k]).of_peak, 2) for k in ("streaming-scan", "skewed-table", "one-hot-row")] == [
        1.0, 0.67, 0.5]
