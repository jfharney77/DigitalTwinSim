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


def test_catalog_power_options_are_the_budgets_parts():
    """The supply, processor and card options carry budget.py's ids and
    names, so the catalog's sums are that module's arithmetic."""
    from app.budget import CARDS, PROCESSORS, SUPPLIES

    by_cat = {c.id: {o.id: o for o in c.options} for c in CATALOG}
    for cat_id, parts in (("power-supply", SUPPLIES), ("processor", PROCESSORS), ("graphics", CARDS)):
        assert set(by_cat[cat_id]) == set(parts), cat_id
        for pid, part in parts.items():
            assert by_cat[cat_id][pid].name == part.name
            if cat_id != "power-supply":
                assert f"{part.watts} W" in by_cat[cat_id][pid].summary, pid


def test_the_supply_is_the_first_category():
    assert CATALOG[0].id == "power-supply"


def test_each_supply_option_states_how_much_of_the_menu_it_holds():
    from app.budget import menu_check

    rows = menu_check()
    for opt, rating in zip(CATALOG[0].options, (500, 750, 1500)):
        held = sum(1 for r in rows if r.total_watts <= rating)
        assert f"{held} of the {len(rows)} listed graphics options" in opt.details, opt.id


def test_the_big_card_is_listed_as_a_single_and_the_max_q_as_a_pair():
    cards = {o.id: o for c in CATALOG if c.id == "graphics" for o in c.options}
    assert cards["rtx-pro-6000"].summary.endswith("Listed as a single.")
    assert cards["rtx-pro-6000-max-q"].summary.endswith("Listed as a single and pair.")
    assert cards["rtx-pro-4000"].summary.endswith("Listed as a single, pair and triple.")


def test_every_processor_option_states_the_unlisted_pairs_sum():
    from app.budget import second_card_by_processor

    options = {o.id: o for c in CATALOG if c.id == "processor" for o in c.options}
    for row in second_card_by_processor():
        text = options[row.cpu_id].details
        assert f"{row.total_watts:,} W" in text and f"{row.rest_room_watts} W" in text
        assert ("inside" in text) == row.fits


def test_every_use_case_is_a_listed_option_that_fits_its_supply():
    """No use case describes a machine Dell does not list or the arithmetic
    rejects, and each build's parts are the ones on its build sheet."""
    from app.budget import MENU, SUPPLIES, build_watts
    from app.usecases import BUILDS

    menu = {o.id: o for o in MENU}
    assert set(BUILDS) == {uc.id for uc in USE_CASES}
    for uc in USE_CASES:
        psu, cpu, option = BUILDS[uc.id]
        cards = menu[option].cards
        assert build_watts(cpu, cards) <= SUPPLIES[psu].rating_w, uc.id
        chosen = {(i.category_id, i.option_id, i.qty) for i in uc.config}
        assert {("power-supply", psu, 1), ("processor", cpu, 1), ("graphics", cards[0], len(cards))} <= chosen


def test_use_cases_span_all_three_supplies():
    from app.usecases import BUILDS

    assert {b[0] for b in BUILDS.values()} == {"psu-500", "psu-750", "psu-1500"}


def test_use_case_sums_are_the_ones_quoted():
    from app.usecases import total

    assert [total(uc.id) for uc in USE_CASES] == [990, 550, 340]
    for uc in USE_CASES:
        assert any(f"{total(uc.id)} W" in p for p in uc.narrative), uc.id


def test_no_dollar_amount_goes_unregistered():
    """Two prices appear in copy, both read on Dell's US page and both in
    the repo's price_watch.json."""
    import json
    import pathlib
    import re

    text = json.dumps([c.model_dump() for c in CATALOG]) + json.dumps(ANATOMY.model_dump())
    stated = set(re.findall(r"\$[0-9][0-9,]*\.[0-9]{2}", text))
    assert stated == {"$4,124.00", "$40.00"}
    watch = json.loads((pathlib.Path(__file__).resolve().parents[3] / "price_watch.json").read_text())
    mine = {e["stated"] for e in watch["entries"] if e["twin"] == "DellProPrecision9T2"}
    assert stated <= mine
