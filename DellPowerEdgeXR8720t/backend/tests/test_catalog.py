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


def test_the_cellsite_endpoint_serves_the_trace_at_every_level():
    from fastapi.testclient import TestClient

    from app.engine import simulate
    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/cellsite").json()
    assert len(base["trace"]) == len(simulate())
    assert base["introTitle"] and base["intro"]
    # Wire keys, checked by hand against frontend/src/types.ts.
    assert {
        "activeRegions", "powerWatts", "fanPercent", "coresOnline",
        "frequencyLocked", "timingLocked", "fronthaulLinksUp", "phyRunning",
        "sectorsOnAir", "unsyncedSectors", "acceleratorCards",
        "serversPerSite", "elapsedSeconds", "cycleCost",
    } <= set(base["trace"][0])
    assert {
        "sectors", "fronthaulPortsNeeded", "transportPortsNeeded",
        "portsNeeded", "coresNeeded", "sledPorts", "sledCores",
        "serversPerSite", "previousPorts", "previousCores",
        "previousServersPerSite", "hccCores", "hccServersPerSite", "note",
        # DCI-239: what one fronthaul port carries.
        "carrierMhz", "streamsPerRadio", "bfpBits", "radioPeakGbps",
        "portGbps", "busiestPortPercent", "fronthaulRows", "fronthaulNote",
        "fronthaulSources",
    } == set(base["arithmetic"])
    one = client.get("/api/cellsite?level=1").json()
    five = client.get("/api/cellsite?level=5").json()
    assert one["trace"][5]["description"] != five["trace"][5]["description"]
    assert client.get("/api/cellsite?level=9").status_code == 422


def test_the_catalog_has_no_accelerator_card_and_one_integrated_option():
    """The accelerator category exists to have one option, the integrated
    one, living on the accelerator region inside the processor."""
    cat = next(c for c in CATALOG if c.id == "accelerator")
    assert [o.id for o in cat.options] == ["vran-boost"]
    assert cat.region_ids == ["vran-boost"]
    assert 9 <= len(CATALOG) <= 11
    assert len(USE_CASES) == 4
