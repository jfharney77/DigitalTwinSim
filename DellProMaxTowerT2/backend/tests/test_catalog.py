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


def test_catalog_power_options_are_the_engines_parts():
    """The supply, processor and card options carry the engine's ids and
    names, so the catalog's sums are the engine's arithmetic."""
    from app.engine import CPUS, GPUS, PSUS

    by_cat = {c.id: {o.id: o for o in c.options} for c in CATALOG}
    for cat_id, parts in (("power-supply", PSUS), ("processor", CPUS), ("graphics", GPUS)):
        assert set(by_cat[cat_id]) == set(parts), cat_id
        for pid, part in parts.items():
            assert by_cat[cat_id][pid].name == part.name


def test_the_supply_is_the_first_category():
    assert CATALOG[0].id == "power-supply"


def test_the_small_supply_option_states_the_shortfall_the_engine_computes():
    from app.engine import fit

    row = fit("psu-360", "ultra9-285k", "rtx-pro-6000")
    (opt,) = [o for o in CATALOG[0].options if o.id == "psu-360"]
    assert not row.fits
    assert f"{row.over_budget_watts} W over" in opt.details


def test_every_use_case_build_fits_its_supply():
    """No use case describes a machine the arithmetic rejects, and each
    build's parts are the ones on its build sheet."""
    from app.engine import fit
    from app.usecases import BUILDS

    assert set(BUILDS) == {uc.id for uc in USE_CASES}
    for uc in USE_CASES:
        psu, cpu, gpu = BUILDS[uc.id]
        assert fit(psu, cpu, gpu).fits, uc.id
        chosen = {(i.category_id, i.option_id) for i in uc.config}
        assert {("power-supply", psu), ("processor", cpu), ("graphics", gpu)} <= chosen


def test_use_cases_span_different_supplies():
    from app.usecases import BUILDS

    assert len({b[0] for b in BUILDS.values()}) == len(BUILDS)


def test_dells_claims_are_labelled_as_dells():
    import json

    text = json.dumps([c.model_dump() for c in CATALOG])
    i = text.index("fastest single-threaded")
    assert "Dell" in text[i - 80 : i + 120]
