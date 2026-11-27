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


def test_the_first_step_rack_keeps_a_dcdc_shelf():
    """NVIDIA's 2026 white paper: racks fed from the 800 V power rack step
    that DC down to 54 V in a shelf of their own. The first use case must
    build with that shelf and not with the native 64:1 stage."""
    uc = next(u for u in USE_CASES if u.id == "power-rack-in-an-ac-hall")
    options = {item.option_id for item in uc.config}
    assert "dcdc-shelf-800-to-54" in options
    assert "llc-64-to-1" not in options
    text = " ".join(uc.narrative)
    assert "not yet the rack the map draws" in text and "54 V" in text


def test_verified_primaries_are_cited_and_not_disowned():
    """The white papers and the OCP documents were opened in the November
    2026 verification pass: they must be in the source list, and no copy
    may still say the twin did not open them or call their figures
    second-hand."""
    import json

    urls = " ".join(s.url for s in ANATOMY.sources)
    for needle in (
        "qq0vy0u48xfr0c81i2m1781pwea64n8v.pdf",
        "7rj0u54stc41tk6s57dbs2p0qdte5874.pdf",
        "dcf-power-distribution-lvdc-white-paper-version-1-0",
        "dcf-power-distribution-lvdc-white-paper-version-1-1-0",
        "ocp-sst-design-specification-v0-3",
    ):
        assert needle in urls, needle
    text = json.dumps([c.model_dump() for c in CATALOG])
    assert "did not open" not in text and "second-hand" not in text


def test_the_bring_up_sequence_names_its_source():
    """NVIDIA publishes no bus bring-up procedure; the order follows OCP's
    LVDC white paper v1.1.0 and the timings are the twin's. Every place
    that describes the sequence has to say whose it is."""
    from app.engine import simulate

    protect = next(s for s in simulate() if s.phase == "protect")
    assert "Open Compute Project" in protect.description
    assert "twin's own" in protect.description
    region = next(r for r in ANATOMY.regions if r.id == "protection")
    assert "Open Compute Project" in region.description
    assert "fuse and disconnect" not in region.description
