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


def _every_served_string():
    """Every string the API can serve, at every reading level."""
    import app.tour  # noqa: F401  (registers the narration)
    from app.anatomy import AGENT_INTRO, AGENT_INTRO_TITLE
    from app.engine import economics, simulate
    from app.leveling import LEVELS, leveled, leveled_all
    from app.models import AgentResponse
    from app.tour import TOUR_RESPONSE

    def walk(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for v in value.values():
                yield from walk(v)
        elif isinstance(value, (list, tuple)):
            for v in value:
                yield from walk(v)

    agent = AgentResponse(trace=simulate(), economics=economics(),
                          intro_title=AGENT_INTRO_TITLE, intro=AGENT_INTRO)
    for level in LEVELS:
        payloads = [leveled(ANATOMY, level), leveled(agent, level),
                    leveled(TOUR_RESPONSE, level),
                    *leveled_all(CATALOG, level), *leveled_all(USE_CASES, level)]
        for payload in payloads:
            yield from walk(payload.model_dump(by_alias=True))


def test_the_cost_claim_is_always_labelled_as_dells_commissioned_figure():
    """The 87% and three-month figures come from an analysis Dell paid
    for. Wherever either appears, at any reading level, the same passage
    says it is Dell's claim and that Dell commissioned it."""
    hits = 0
    for text in _every_served_string():
        if "87%" in text or "three months" in text:
            hits += 1
            assert "Dell claims" in text, text[:120]
            assert "commissioned" in text, text[:120]
    assert hits >= 8, "the claim should be stated, with its label, in several places"


def test_the_twin_never_states_the_saving_as_its_own_number():
    """The twin's arithmetic gives displaced dollars, never a percentage
    saving of its own."""
    import re

    for text in _every_served_string():
        for m in re.finditer(r"(\d+)\s?%", text):
            if "lower spend" in text[m.start(): m.start() + 40] or "sav" in text[m.start(): m.start() + 40]:
                assert m.group(1) == "87", text[:120]


def test_cross_references_to_the_sibling_twins():
    text = " ".join(_every_served_string())
    for twin in ("DellProMaxGB300", "DellProMaxPlus", "DellFortZero"):
        assert twin in text, twin
