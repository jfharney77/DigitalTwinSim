"""The side-by-side view's counterfactual map (future_enhancements/12)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL, NOT_IN_A_LOCAL_PC
from app.engine import STREAMING_STAGES, arithmetic, local_ledger, simulate, stage_ledger
from app.main import app
from app.viz import HERO_COUNTERS
from twinkit.compare import counterfactual_problems


def test_the_counterfactual_map_lines_up_with_the_twins_own():
    assert counterfactual_problems(
        ANATOMY, COUNTERFACTUAL.anatomy, COUNTERFACTUAL.lit_with, trace=simulate()
    ) == []


def test_every_promoted_part_lights_on_some_step_and_not_on_the_first():
    """The right pane must change with the cursor: each promoted part is dark
    at step 0 and lit somewhere, by the trace or through lit_with."""
    trace = simulate()
    base = {r.id: r for r in ANATOMY.regions}
    for region in COUNTERFACTUAL.anatomy.regions:
        if base[region.id].kind != "ghost":
            continue
        sources = {region.id, *COUNTERFACTUAL.lit_with.get(region.id, [])}
        lit = [bool(sources & set(s.active_regions)) for s in trace]
        assert not lit[0] and any(lit), region.id


def test_the_local_pc_has_no_network_and_no_rented_rig():
    other = {r.id: r for r in COUNTERFACTUAL.anatomy.regions}
    for region in ANATOMY.regions:
        if region.zone == "device":
            assert other[region.id].kind != "ghost", region.id
        else:
            assert region.id in NOT_IN_A_LOCAL_PC
            assert other[region.id].kind == "ghost", region.id


def test_the_two_machines_share_inputs_and_differ_in_the_streaming_stages():
    """Same stage times in, and the only difference is the four stages that
    exist because the game is streamed."""
    streamed, local = stage_ledger(), local_ledger()
    for stage, us in streamed.items():
        if stage in STREAMING_STAGES:
            assert local[stage] == 0 < us
        else:
            assert local[stage] == us
    closed = next(s for s in simulate() if s.phase == "photon")
    assert closed.round_trip_us - arithmetic().local_round_trip_us == sum(
        streamed[s] for s in STREAMING_STAGES
    )


def test_the_hero_counter_has_a_counterfactual_from_the_trace():
    """A local PC keeps on the device what the stream keeps in the cloud."""
    hero = next(h for h in HERO_COUNTERS if h.field == "gameDataOnDeviceGb")
    assert hero.counterfactual_field == "gameDataInCloudGb"
    dumped = [s.model_dump(by_alias=True) for s in simulate()]
    assert all(d[hero.field] == 0 for d in dumped)
    assert dumped[-1][hero.counterfactual_field] == 148.02


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] and body["baseTitle"] and body["note"]
    assert len(body["captions"]) == 2
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()
