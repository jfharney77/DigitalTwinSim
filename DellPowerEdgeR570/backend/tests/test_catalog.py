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


def test_the_pack_endpoint_serves_the_trace_at_every_level():
    from fastapi.testclient import TestClient

    from app.engine import simulate
    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/pack").json()
    assert len(base["trace"]) == len(simulate())
    assert base["introTitle"] and base["intro"]
    assert {"serverCount", "strandedCores", "strandedMemoryGb", "openedBy",
            "servers", "workloadsOffline", "serversOverLimit"} <= set(base["trace"][0])
    assert base["scenario"]["processor"]["memoryCeilingGb"] == 1024
    assert base["outcome"]["binding"] == "memory"
    assert [r["processorId"] for r in base["comparison"]] == [
        "e-core-144", "e-core-96", "p-core-86", "p-core-64"
    ]
    one = client.get("/api/pack?level=1").json()
    five = client.get("/api/pack?level=5").json()
    assert one["trace"][5]["description"] != five["trace"][5]["description"]
    assert client.get("/api/pack?level=9").status_code == 422


def test_every_listed_scenario_plays_and_an_unknown_one_is_a_404():
    from fastapi.testclient import TestClient

    from app.main import app as api
    from app.presets import DEFAULT_SCENARIO_ID, SCENARIOS

    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIOS)
    assert len(listed) == 3 * 4 * 3 * 2
    default = client.get("/api/pack").json()
    assert default == client.get(f"/api/pack?scenario={DEFAULT_SCENARIO_ID}").json()
    for s in listed:
        body = client.get(f"/api/pack?scenario={s['id']}")
        assert body.status_code == 200, s["id"]
        assert body.json()["scenario"]["id"] == s["id"]
    assert client.get("/api/pack?scenario=no-such-fleet").status_code == 404


def test_use_case_outcomes_are_the_engines_numbers():
    """Every count on the use-case page is read from the engine, and each
    use case points at a scenario the twin can play."""
    from app.engine import outcome
    from app.presets import SCENARIOS

    by_id = {u.id: u for u in USE_CASES}
    for u in USE_CASES:
        assert u.scenario_id in SCENARIOS, u.id
    db = {s.label: s.value for s in by_id["in-memory-database"].outcomes}
    assert db["On the 144-core E-core processor"] == "4 servers, opened by memory"
    assert db["On the 86-core P-core processor"] == "3 servers, opened by cores"
    assert db["Cores bought and stranded there"] == "336 of 576"
    web = {s.label: s.value for s in by_id["web-and-application-tier"].outcomes}
    assert web["On the 144-core E-core processor"] == "2 servers, opened by cores"
    assert web["On the 86-core P-core processor"] == "4 servers, opened by cores"
    inf = {s.label: s.value for s in by_id["edge-inference"].outcomes}
    assert inf["With one 800 W supply"] == "6 servers, opened by the power budget"
    assert inf["With two 1500 W supplies"] == "2 servers, opened by accelerator positions"
    assert inf["Workloads offline when feed A is lost, 1+0"] == "9"
    assert inf["Workloads offline when feed A is lost, 1+1"] == "0"
    played = outcome(SCENARIOS[by_id["edge-inference"].scenario_id])
    assert played.server_count == 2 and played.workloads_offline == 0


def test_the_catalog_options_the_engine_takes_are_the_presets():
    """The processor and power options a reader can choose on the trace page
    are catalog entries under the same ids."""
    from app.presets import POWER, PROCESSORS

    options = {c.id: {o.id: o for o in c.options} for c in CATALOG}
    for pid, p in PROCESSORS.items():
        assert pid in options["processor"], pid
        assert str(p.cores) in options["processor"][pid].name
    for wid, w in POWER.items():
        assert wid in options["power"], wid
        assert str(w.rated_watts) in options["power"][wid].name
        assert w.arrangement in options["power"][wid].name
