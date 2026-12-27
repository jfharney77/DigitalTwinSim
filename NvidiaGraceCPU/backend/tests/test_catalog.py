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


def test_the_watts_endpoint_serves_the_trace_at_every_level():
    from fastapi.testclient import TestClient

    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/watts").json()
    assert len(base["trace"]) == len(simulate_trace())
    assert base["introTitle"] and base["intro"]
    assert {"dimmSlots", "memoryUpgradableGb", "nodesWithinBudget",
            "cfNodesWithinBudget", "coresWatts", "memoryWatts", "restWatts",
            "nodeWatts", "rackWatts", "budgetWatts", "cfMemoryWatts",
            "memoryReplacedGb", "coresReplacedWithMemory", "cycleCost"} <= set(base["trace"][0])
    one = client.get("/api/watts?level=1").json()
    five = client.get("/api/watts?level=5").json()
    assert one["trace"][4]["description"] != five["trace"][4]["description"]
    assert client.get("/api/watts?level=9").status_code == 422
    assert client.get("/api/health").status_code == 200


def test_every_use_case_says_whether_it_is_sourced_or_representative():
    for uc in USE_CASES:
        assert uc.summary.startswith("Sourced") or "epresentative" in uc.summary, uc.id
    assert sum(uc.summary.startswith("Sourced") for uc in USE_CASES) == 1


def test_the_counterfactual_is_never_sold_as_a_product():
    cf = next(o for c in CATALOG for o in c.options if o.id == "dimms-in-slots")
    assert "not a" in cf.details and "product" in cf.details


def test_the_successor_is_not_drawn_and_carries_its_status():
    vera = next(c for c in CATALOG if c.id == "successor")
    assert vera.region_ids == []
    assert "March 16, 2026" in vera.limits
    assert "NVIDIA's Vera product page" in vera.options[0].details
    assert "field-replaceable" in vera.options[0].details


def test_use_case_arithmetic_matches_the_engine():
    from app.engine import CF_NODE_WATTS, CORES, NODE_WATTS

    assert 384 * CORES == 55_296
    assert 384 * (CF_NODE_WATTS - NODE_WATTS) == 49_152


def simulate_trace():
    from app.engine import simulate

    return simulate()
