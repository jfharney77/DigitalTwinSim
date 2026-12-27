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


def test_served_prose_has_no_unrendered_markdown():
    """The UI renders these strings as plain text, so `*word*` emphasis
    would show up as literal asterisks (it did, on the use-case page)."""
    import json
    import re

    from app.engine import simulate

    emphasis = re.compile(r"(?<![\w*])\*[A-Za-z][^*\n]*\*(?![\w*])")
    payloads = [ANATOMY, *CATALOG, *USE_CASES, *simulate()]
    for payload in payloads:
        text = json.dumps(payload.model_dump(by_alias=True))
        assert not emphasis.search(text), emphasis.search(text).group(0)


def test_card_options_quote_the_budget_the_engine_computes():
    from app.engine import builds

    rows = {b.id: b for b in builds()}
    opts = {o.id: o for c in CATALOG for o in c.options}
    for opt_id, build_id in (("rtx-5060-ti", "265f-5060ti"), ("rtx-5070", "265f-5070"),
                             ("rtx-5080", "265f-5080"), ("core-ultra-9-285k", "285k-5080")):
        row = rows[build_id]
        text = opts[opt_id].details
        assert f"= {row.dc_load_watts} W (estimate)" in text, opt_id
        assert ("inside" if row.fits_supply else "over") in text, opt_id
        assert f"{abs(row.headroom_on_supply_watts)} W" in text, opt_id


def test_every_use_case_runs_a_build_the_engine_budgets():
    from app.engine import builds
    from app.usecases import BUILD_OF

    rows = {b.id for b in builds()}
    assert set(BUILD_OF) == {uc.id for uc in USE_CASES}
    assert set(BUILD_OF.values()) <= rows


def test_the_use_cases_quote_the_sensitivity_the_engine_computes():
    import json

    from app.engine import sensitivity

    heads = [c.headroom_watts for c in sensitivity()]
    text = json.dumps([u.model_dump() for u in USE_CASES])
    assert (min(heads), max(heads)) == (46, 98)
    assert "46 to 98 W" in text


def test_only_the_500_watt_supply_is_a_catalog_option():
    """Dell's page shows no other supply, so the catalog invents none."""
    (supply,) = [c for c in CATALOG if c.id == "power-supply"]
    assert [o.id for o in supply.options] == ["psu-500-platinum"]
    assert "RTX 5060 Ti build only" in supply.limits


def test_no_dollar_amount_is_served():
    """Prices on Dell's page moved between the catalog item and the build;
    the twin quotes none (no price_watch.json row)."""
    import json

    from app.supply import supply_response
    from app.tour import TOUR_RESPONSE

    text = json.dumps(
        [ANATOMY.model_dump()] + [c.model_dump() for c in CATALOG]
        + [u.model_dump() for u in USE_CASES] + [s.model_dump() for s in __import__("app.engine").engine.simulate()]
        + [supply_response().model_dump(), TOUR_RESPONSE.model_dump()]
    )
    assert "$" not in text
