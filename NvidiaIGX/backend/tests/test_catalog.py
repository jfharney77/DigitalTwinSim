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


def test_the_frame_endpoint_serves_the_trace_at_every_level():
    from fastapi.testclient import TestClient

    from app.engine import FRAME_LEDGER, STOP_LEDGER, simulate
    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/frame").json()
    assert len(base["trace"]) == len(simulate())
    assert base["introTitle"] and base["intro"]
    assert {"glassToGlassMs", "stopLatencyMs", "safeStopAsserted",
            "safetyActionsDependingOnAiStack", "aiPathAlive", "hungRegions",
            "heartbeatsMissed", "machineMoving", "stageMs", "elapsedMs"} <= set(base["trace"][0])
    assert sum(l["ms"] for l in base["frameLedger"]) == sum(l.ms for l in FRAME_LEDGER)
    assert sum(l["ms"] for l in base["stopLedger"]) == sum(l.ms for l in STOP_LEDGER)
    one = client.get("/api/frame?level=1").json()
    five = client.get("/api/frame?level=5").json()
    assert one["trace"][3]["description"] != five["trace"][3]["description"]
    assert client.get("/api/frame?level=9").status_code == 422


def test_the_anatomy_endpoint_serves_the_graph():
    from fastapi.testclient import TestClient

    from app.main import app as api

    body = TestClient(api).get("/api/anatomy").json()
    assert {l["kind"] for l in body["links"]} == {"frame", "requires", "monitors", "manages"}
    assert [a["id"] for a in body["safetyActions"]] == ["heartbeat-stop", "fault-stop"]


def test_use_cases_state_their_basis():
    """Every use case says whether it is sourced or representative."""
    for uc in USE_CASES:
        assert uc.summary.startswith(("Sourced", "Representative")), uc.id
        assert any(o.label == "Basis" for o in uc.outcomes), uc.id


def test_catalog_size_and_coverage():
    assert 8 <= len(CATALOG) <= 11
    covered = {rid for c in CATALOG for rid in c.region_ids}
    assert covered == {r.id for r in ANATOMY.regions}
