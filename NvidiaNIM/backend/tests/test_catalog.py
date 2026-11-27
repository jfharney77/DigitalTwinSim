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
    from app.anatomy import STARTUP_INTRO, STARTUP_INTRO_TITLE
    from app.engine import ledger, simulate
    from app.leveling import LEVELS, leveled, leveled_all
    from app.models import StartupResponse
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

    startup = StartupResponse(trace=simulate(), ledger=ledger(),
                              intro_title=STARTUP_INTRO_TITLE, intro=STARTUP_INTRO)
    for level in LEVELS:
        payloads = [leveled(ANATOMY, level), leveled(startup, level),
                    leveled(TOUR_RESPONSE, level),
                    *leveled_all(CATALOG, level), *leveled_all(USE_CASES, level)]
        for payload in payloads:
            yield from walk(payload.model_dump(by_alias=True))


def test_catalog_has_eight_to_eleven_categories_and_three_use_cases():
    assert 8 <= len(CATALOG) <= 11
    assert len(USE_CASES) == 3


def test_every_use_case_says_whether_it_is_sourced_or_representative():
    for uc in USE_CASES:
        assert uc.summary.startswith(("Representative.", "Sourced.")), uc.id


def test_the_price_is_always_attributed_to_nvidia():
    """The per-GPU licence figure is NVIDIA's list figure from its FAQ.
    Wherever it appears, the same passage says whose it is."""
    hits = 0
    for text in _every_served_string():
        if "$4,500" in text:
            hits += 1
            assert "NVIDIA's" in text and "FAQ" in text, text[:120]
    assert hits >= 3


def test_the_pre_built_engine_story_is_dated_to_the_old_line():
    """Research changed the brief: per-GPU TensorRT-LLM engines are NIM
    1.x. Wherever TensorRT-LLM is named, the passage says it is 1.x or
    removed."""
    hits = 0
    for text in _every_served_string():
        if "TensorRT-LLM" in text:
            hits += 1
            assert "1.x" in text, text[:120]
    assert hits >= 3


def test_every_catalog_region_kind_is_reachable():
    covered = {rid for c in CATALOG for rid in c.region_ids}
    assert covered == {r.id for r in ANATOMY.regions}


def test_cross_references_to_the_sibling_twins():
    text = " ".join(_every_served_string())
    for twin in ("DellDesksideAgenticAI", "DellProMaxPlus", "DellPowerEdgeXE9712",
                 "DellPrivateCloud", "NvidiaTriton"):
        assert twin in text, twin


def test_the_exclusion_wording_is_always_dated_to_the_older_pages():
    """Verification changed this: NIM 2.0.13 said profiles that do not fit
    are excluded from selection; 2.1.6 makes the estimate advisory. Wherever
    exclusion is mentioned, the passage says which release said it."""
    hits = 0
    for text in _every_served_string():
        if "excluded" in text:
            hits += 1
            assert "2.0.13" in text, text[:120]
    assert hits >= 3


def test_both_licensing_statements_are_reported_and_attributed():
    by_id = {o.id: o for c in CATALOG for o in c.options}
    base = by_id["nim-base"].details
    assert "no charge" in base and "offerings page" in base
    assert "FAQ" in base and "production" in base
    assert "does not reconcile" in base
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Offerings page" in stats["Licensing (NVIDIA)"]
    assert "FAQ" in stats["Licensing (NVIDIA)"]


def test_the_documented_fallback_is_stated_and_not_modelled():
    stats = {s.label: s.value for s in ANATOMY.stats}
    value = stats["When no profile's estimate fits"]
    assert "2.1.6" in value and "fallback" in value and "Not modelled" in value
    assert stats["Current release when checked"].startswith("2.1.6")
