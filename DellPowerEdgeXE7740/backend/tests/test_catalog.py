"""Integrity checks for the catalog and use cases: ids unique, region
references real, and every use-case config line resolves to a real option."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import POPULATIONS, budget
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


def test_every_watt_figure_in_the_prose_is_one_the_engine_or_dell_gives():
    """Catalog and use-case prose quotes budgets. Each "N,NNN W" in it must
    be a figure the engine computes for some listed configuration, or one of
    Dell's own ratings, so the copy cannot drift from the model."""
    import json
    import re

    known = {3200, 2900, 2400, 3360, 2160, 1000}
    configs = [("dw", n, w) for n in (2, 4, 6, 8) for w in (350, 400, 600)]
    configs += [("sw", n, w) for n in (8, 16) for w in (72, 75)]
    for pop, cards, watts in configs:
        assert cards <= POPULATIONS[pop].cards
        for volts in (230, 208):
            for failed in ((), ("psu-3",)):
                b = budget(pop, cards, volts, failed, card_watts=watts)
                known |= {abs(v) for v in b if isinstance(v, int)}
    known |= {3 * 2400, 6 * 600 + 3360}  # the 2400 W supply's row in Dell's matrix
    figure = re.compile(r"(\d{1,2},\d{3}) W")
    for payload in [*CATALOG, *USE_CASES]:
        text = json.dumps(payload.model_dump(by_alias=True))
        for match in figure.findall(text):
            assert int(match.replace(",", "")) in known, match


def test_the_accelerator_list_is_dells_six_cards_with_a_checked_date():
    from app.catalog import CHECKED_ON

    cards = next(c for c in CATALOG if c.id == "accelerators")
    assert [o.id for o in cards.options] == [
        "h200-nvl", "h100-nvl", "l40s", "rtx-pro-6000", "gaudi-3", "l4",
    ]
    assert CHECKED_ON in cards.limits
    wide = [o for o in cards.options if o.summary.startswith("Double-wide")]
    thin = [o for o in cards.options if o.summary.startswith("Single-wide")]
    assert len(wide) == 5 and [o.id for o in thin] == ["l4"]


def test_use_case_outcomes_are_the_engines_figures():
    by_id = {uc.id: {s.label: s.value for s in uc.outcomes} for uc in USE_CASES}
    wide = by_id["fine-tuning-eight-wide"]
    thin = by_id["inference-sixteen-thin"]
    assert wide["Accelerator budget"] == "4,800 W" and thin["Accelerator budget"] == "1,200 W"
    assert wide["Headroom at 208 V, one supply failed"] == "-2,360 W"
    assert thin["Headroom at 208 V, one supply failed"] == "1,240 W"
    assert "Dell's inlet-air limit, cage full" not in by_id["half-now-full-later"]
