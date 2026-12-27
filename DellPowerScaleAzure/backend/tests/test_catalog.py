"""Integrity checks for the catalog and use cases: ids unique, region
references real, and every use-case config line resolves to a real option."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import USE_CASES


def test_category_ids_unique():
    ids = [c.id for c in CATALOG]
    assert len(ids) == len(set(ids))


def test_option_ids_unique_across_catalog():
    ids = [o.id for c in CATALOG for o in c.options]
    assert len(ids) == len(set(ids))


def test_region_ids_are_real_anatomy_regions():
    region_ids = {r.id for r in ANATOMY.regions}
    for cat in CATALOG:
        for rid in cat.region_ids:
            assert rid in region_ids, f"{cat.id}: unknown region {rid!r}"


def test_categories_have_content():
    for cat in CATALOG:
        assert cat.options, f"{cat.id} has no options"
        assert cat.blurb and cat.limits
        for opt in cat.options:
            assert opt.summary and opt.details


def test_use_case_configs_reference_real_options():
    by_category = {c.id: {o.id for o in c.options} for c in CATALOG}
    for uc in USE_CASES:
        for item in uc.config:
            assert item.category_id in by_category, (
                f"{uc.id}: unknown category {item.category_id!r}"
            )
            assert item.option_id in by_category[item.category_id], (
                f"{uc.id}: option {item.option_id!r} not in {item.category_id!r}"
            )


def test_use_case_quantities_positive():
    for uc in USE_CASES:
        assert all(item.qty >= 1 for item in uc.config)


def test_use_cases_have_narrative_and_rationale():
    ids = [uc.id for uc in USE_CASES]
    assert len(ids) == len(set(ids))
    for uc in USE_CASES:
        assert len(uc.narrative) >= 2, f"{uc.id}: needs >=2 narrative paragraphs"
        assert uc.config, f"{uc.id}: empty config"
        assert all(item.rationale for item in uc.config)


def test_the_first_decision_is_who_operates_it():
    assert CATALOG[0].id == "edition"
    assert {o.id for o in CATALOG[0].options} == {"customer-managed", "dell-managed"}


def test_there_is_no_conversion_or_integration_category():
    """The product's claim is that neither exists, so the catalog must not
    quietly sell one."""
    for cat in CATALOG:
        for word in ("conver", "migrat", "gateway", "connector"):
            assert word not in cat.id and word not in cat.name.lower(), cat.id


def test_the_unpublished_parts_of_the_dell_managed_edition_are_said():
    managed = next(o for c in CATALOG for o in c.options if o.id == "dell-managed")
    assert "not published" in managed.details
    assert "Microsoft" in managed.details and "Blocks & Files" in managed.details


def test_replication_is_never_sold_as_backup():
    sync = next(o for c in CATALOG for o in c.options if o.id == "synciq-scheduled")
    assert "not a backup" in sync.details
    dr = next(u for u in USE_CASES if u.id == "cloud-dr")
    assert any("not a backup" in p for p in dr.narrative)


def test_every_category_points_at_the_map():
    for cat in CATALOG:
        assert cat.region_ids, cat.id
