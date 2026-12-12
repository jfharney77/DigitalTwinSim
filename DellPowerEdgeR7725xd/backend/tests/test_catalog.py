from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import USE_CASES


def test_catalog_regions_resolve():
    known = {r.id for r in ANATOMY.regions}
    for category in CATALOG:
        assert category.region_ids and set(category.region_ids) <= known, category.id
        assert category.options


def test_use_case_config_resolves():
    options = {(c.id, o.id) for c in CATALOG for o in c.options}
    assert len(USE_CASES) == 3
    for case in USE_CASES:
        for item in case.config:
            assert (item.category_id, item.option_id) in options, (case.id, item)
