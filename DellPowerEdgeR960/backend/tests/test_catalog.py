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


def test_every_region_belongs_to_a_category():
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


def test_new_copy_has_no_em_dashes():
    import json

    from app.anatomy import PLACEMENT_INTRO
    from app.engine import simulate
    from app.leveling import registry
    from app.tour import TOUR_RESPONSE

    payloads = [ANATOMY, *CATALOG, *USE_CASES, *simulate(), TOUR_RESPONSE]
    text = json.dumps([p.model_dump() for p in payloads], ensure_ascii=False) + PLACEMENT_INTRO
    text += "".join(v for variants in registry().values() for v in variants.values())
    assert "—" not in text


def test_the_placement_endpoint_serves_the_trace_at_every_level():
    from fastapi.testclient import TestClient

    from app.engine import simulate
    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/placement").json()
    assert len(base["trace"]) == len(simulate())
    assert base["introTitle"] and base["intro"]
    assert {"socketsOnline", "coresOnline", "dimmsTrained", "memoryInstalledGb",
            "memoryOnlineGb", "memoryUsedGb", "memoryFreeGb", "memoryNotOnlineGb",
            "nodeUsedGb", "accessesPer10k", "localPer10k", "remotePer10k",
            "latencyMultiple", "bandwidthPerSocketGbs", "bandwidthLimiter",
            "policy", "querying", "cycleCost"} <= set(base["trace"][0])
    arith = base["arithmetic"]
    assert arith["dimmsPerSocket"] == 16 and arith["memoryPerSocketGb"] == 4096
    assert arith["peakGbsPerSocket"] == 281.6
    assert arith["peakGbsPerSocketOnePerChannel"] == 307.2
    assert arith["interleavedLatencyMultiple"] == 1.525
    assert arith["awareLatencyMultiple"] == 1.07
    one = client.get("/api/placement?level=1").json()
    five = client.get("/api/placement?level=5").json()
    assert one["trace"][3]["description"] != five["trace"][3]["description"]
    assert [s["label"] for s in one["trace"]] == [s["label"] for s in five["trace"]]
    assert client.get("/api/placement?level=9").status_code == 422


def test_the_catalog_lists_both_placements_and_says_the_model_is_the_twins():
    by_id = {c.id: c for c in CATALOG}
    assert {o.id for o in by_id["placement"].options} == {"interleaved", "numa-aware"}
    assert "No Dell or Intel figure" in by_id["placement"].limits


def test_every_use_case_chooses_a_placement():
    """The build sheet is not finished until the data has been placed."""
    for uc in USE_CASES:
        picks = {(i.category_id, i.option_id) for i in uc.config}
        assert ("placement", "numa-aware") in picks, uc.id
        assert ("processors", "four-processors") in picks, uc.id
