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


def test_the_airflow_design_is_the_first_category_and_carries_the_engines_layouts():
    """The layout options are the engine's layouts, so the catalog's sums
    are the engine's arithmetic."""
    from app.engine import LAYOUTS

    assert CATALOG[0].id == "airflow-design"
    assert [o.id for o in CATALOG[0].options] == [layout.id for layout in LAYOUTS]


def test_layout_options_state_the_balance_the_engine_computes():
    from app.engine import layouts

    opts = {o.id: o for o in CATALOG[0].options}
    for row in layouts():
        text = opts[row.id].details
        assert f"{row.fan_in_cfm} CFM in" in text, row.id
        assert f"{row.fan_out_cfm} CFM out" in text, row.id
        assert f"{row.unfiltered_in_cfm} CFM enters unfiltered" in text, row.id
    assert "below room pressure" in opts["flipped"].details
    assert "Not a Dell configuration" in opts["flipped"].summary or "Not a Dell" in opts["flipped"].summary


def test_fan_options_quote_the_engines_bank_flows():
    from app.engine import FANS

    by_cat = {c.id: {o.id: o for o in c.options} for c in CATALOG}
    for bank, opt_id in zip(FANS, ("front-180", "bottom-140", "top-120")):
        details = by_cat["intake-fans"][opt_id].details
        assert f"{bank.count * bank.cfm_each} CFM" in details and "illustrative" in details


def test_every_use_case_runs_a_positive_layout():
    """No use case describes a case at negative pressure, and each one's
    build sheet names the layout it runs."""
    from app.engine import layouts
    from app.usecases import LAYOUT_OF

    rows = {r.id: r for r in layouts()}
    assert set(LAYOUT_OF) == {uc.id for uc in USE_CASES}
    for uc in USE_CASES:
        row = rows[LAYOUT_OF[uc.id]]
        assert row.positive and row.unfiltered_in_cfm == 0, uc.id
        assert ("airflow-design", row.id) in {(i.category_id, i.option_id) for i in uc.config}


def test_the_stacked_cache_is_a_catalog_entry():
    by_cat = {c.id: {o.id: o for o in c.options} for c in CATALOG}
    text = by_cat["processor"]["ryzen7-9850x3d"].details
    assert "3D V-Cache" in text and "stack" in text and "96 MB" in text


def test_dells_claims_are_labelled_as_dells():
    import json

    text = json.dumps([c.model_dump() for c in CATALOG] + [u.model_dump() for u in USE_CASES])
    for needle in ("45%", "13%", "25% more"):
        start = 0
        while (i := text.find(needle, start)) >= 0:
            assert "Dell" in text[max(0, i - 200): i + 200], needle
            start = i + 1
