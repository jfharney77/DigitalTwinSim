"""Integrity checks for the catalog and use cases: ids unique, region
references real, and every use-case config line resolves to a real option."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import USE_CASES


def test_category_ids_unique():
    ids = [c.id for c in CATALOG]
    assert len(ids) == len(set(ids))
    assert 8 <= len(CATALOG) <= 11


def test_option_ids_unique_across_catalog():
    ids = [o.id for c in CATALOG for o in c.options]
    assert len(ids) == len(set(ids))


def test_region_ids_are_real_anatomy_regions():
    region_ids = {r.id for r in ANATOMY.regions}
    for cat in CATALOG:
        assert cat.region_ids, cat.id
        for rid in cat.region_ids:
            assert rid in region_ids, f"{cat.id}: unknown region {rid!r}"


def test_every_region_is_reachable_from_some_category():
    covered = {rid for cat in CATALOG for rid in cat.region_ids}
    assert covered == {r.id for r in ANATOMY.regions}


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
    assert len(ids) == len(set(ids)) == 3
    for uc in USE_CASES:
        assert len(uc.narrative) >= 2, f"{uc.id}: needs >=2 narrative paragraphs"
        assert uc.config, f"{uc.id}: empty config"
        assert all(item.rationale for item in uc.config)
        assert uc.outcomes


def test_every_use_case_says_sourced_or_representative():
    for uc in USE_CASES:
        assert uc.summary.startswith(("Sourced", "Representative")), uc.id


def test_served_prose_has_no_unrendered_markdown():
    """The UI renders these strings as plain text, so `*word*` emphasis
    would show up as literal asterisks."""
    import json
    import re

    from app.engine import simulate

    emphasis = re.compile(r"(?<![\w*])\*[A-Za-z][^*\n]*\*(?![\w*])")
    payloads = [ANATOMY, *CATALOG, *USE_CASES, *simulate()]
    for payload in payloads:
        text = json.dumps(payload.model_dump(by_alias=True))
        assert not emphasis.search(text), emphasis.search(text).group(0)


def test_the_sense_code_is_the_first_category_and_matches_the_engine():
    """The sense-code options carry the engine's ids and figures, so the
    catalog's claims are the engine's arithmetic."""
    from app.engine import SENSE_STATES

    assert CATALOG[0].id == "sense-code"
    opts = {o.id: o for o in CATALOG[0].options}
    assert list(opts) == list(SENSE_STATES)
    for sid, s in SENSE_STATES.items():
        if s.sustained_w:
            assert f"{s.sustained_w} W sustained" in opts[sid].summary
            assert f"{s.initial_w} W at power-up" in opts[sid].summary
        assert s.basis in opts[sid].details


def test_the_capped_options_state_the_overage_the_engine_computes():
    from app.engine import sense_row

    opts = {o.id: o for o in CATALOG[0].options}
    for sid in ("open-ground", "ground-open", "shorted"):
        row = sense_row(sid)
        assert row.ignored_above_limit_watts > 0
        assert f"{row.ignored_above_limit_watts} W over the limit" in opts[sid].details
        assert f"caps itself at {row.card_watts} W" in opts[sid].details
    assert "does not start" in opts["open-open"].details


def test_the_founders_edition_option_states_the_limitation_with_engine_numbers():
    from app.engine import PINS_MONITORED_INDIVIDUALLY, POWER_PINS, sharing_table

    (cat,) = [c for c in CATALOG if c.id == "input-design"]
    (fe,) = [o for o in cat.options if o.id == "founders-edition"]
    assert f"{PINS_MONITORED_INDIVIDUALLY} of {POWER_PINS}" in fe.summary
    uneven = next(r for r in sharing_table() if r.id == "uneven")
    assert f"{uneven.max_pin_amps} A" in fe.details


def test_use_cases_run_on_real_sense_codes_and_quote_the_engine():
    from app.engine import SENSE_STATES, sense_row
    from app.usecases import SETUPS

    assert set(SETUPS) == {uc.id for uc in USE_CASES}
    for uc in USE_CASES:
        sid = SETUPS[uc.id]
        assert sid in SENSE_STATES
        assert ("sense-code", sid) in {(i.category_id, i.option_id) for i in uc.config}
        row = sense_row(sid)
        values = " ".join(s.value for s in uc.outcomes)
        assert f"{row.above_limit_watts} W" in values, uc.id
    assert len(set(SETUPS.values())) >= 2


def test_reported_behaviour_is_attributed():
    """The 450 W cap and the uneven-current measurement are other people's
    findings; the text that leans on them names whose."""
    import json

    text = json.dumps([u.model_dump() for u in USE_CASES])
    assert "ComputerBase" in text and "der8auer" in text and "Hackaday" in text
    cat = json.dumps([c.model_dump() for c in CATALOG])
    assert "ComputerBase" in cat and "Buildzoid" in cat


def test_cross_referenced_twins_are_named():
    import json

    text = json.dumps([c.model_dump() for c in CATALOG])
    for name in ("DellProMaxTowerT2", "DellAlienwareArea51", "GPU twin"):
        assert name in text, name
