"""TI-035: one failed supply leaves the server up and lowers the ceiling."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import parts_above, simulate
from app.main import app
from app.rules import BUILDS, CHASSIS, EDGE2, ceiling, with_one_supply
from twinkit.testing import TraceProfile, assert_trace_invariants

PROFILE = TraceProfile(
    phases=["order", "rack", "power-on", "warm", "psu-failed", "cooled", "replaced"],
    anatomy=ANATOMY,
)
#: At or below Edge1 there is nothing to cool.
NOT_OVER = TraceProfile(phases=[p for p in PROFILE.phases if p != "cooled"], anatomy=ANATOMY)
client = TestClient(app)


def test_edge2_is_55_with_the_pair_and_50_with_one_supply_in_both_chassis():
    for ch in CHASSIS:
        assert ceiling(EDGE2.parts, ch).limit_c == 55
        single = ceiling(with_one_supply(EDGE2.parts), ch)
        assert (single.limit_c, single.binding_parts) == (50, ("psu-single",))


def test_the_server_stays_up_and_the_count_is_1_only_between_failure_and_remedy():
    for ch in CHASSIS:
        t = simulate(ch, "edge2", psu_state="fail")
        assert_trace_invariants(t, PROFILE)
        powered = [s for s in t if s.phase not in ("order", "rack")]
        assert all(s.server_up and s.psus_online >= 1 for s in powered)
        over = [s for s in t if s.parts_running_above_their_line]
        assert [(s.phase, s.ambient_c, s.parts_running_above_their_line) for s in over] == [("psu-failed", 52.0, 1)]
        assert over[0].parts_above_their_line == ["psu-single"]
        assert (over[0].ceiling_now_c, over[0].headroom_c, over[0].failed_supply) == (50, -2, "psu-2")


def test_cooling_clears_the_count_and_replacing_restores_55():
    t = simulate("front", "edge2", psu_state="fail")
    cooled = next(s for s in t if s.phase == "cooled")
    assert (cooled.ambient_c, cooled.psus_online, cooled.ceiling_now_c) == (50, 1, 50)
    assert cooled.parts_running_above_their_line == 0
    first, back = [s for s in t if s.phase == "replaced"]
    assert (first.ceiling_now_c, first.psus_online, first.failed_supply) == (55, 2, None)
    assert (back.ambient_c, back.parts_running_above_their_line) == (52, 0)
    # Replacing without cooling would also do it: at 52 °C the pair is inside.
    assert parts_above(EDGE2.parts, "front", 52) == []


def test_at_50_or_below_the_failure_changes_no_count():
    for ch in CHASSIS:
        for b in (*BUILDS.values(), EDGE2):
            for amb in (25, 35, 40, 45, 50):
                assert len(parts_above(b.parts, ch, amb)) == len(parts_above(with_one_supply(b.parts), ch, amb)), (b.id, ch, amb)
        for b in BUILDS:
            t = simulate(ch, b, psu_state="fail")
            assert_trace_invariants(t, NOT_OVER)
            assert not any(s.parts_running_above_their_line for s in t), (b, ch)


def test_the_default_order_carries_no_scenario_field():
    d = client.get("/api/order").json()
    assert "scenario" not in d and "supplyRows" not in d
    assert [b["id"] for b in d["builds"]] == list(BUILDS)
    for s in d["trace"]:
        assert not {"serverUp", "ceilingNowC", "failedSupply", "partsAboveTheirLine"} & set(s)
    assert client.get("/api/order?scenario=baseline").json() == d


def test_the_scenario_route_and_its_table():
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["baseline", "psu-fail"]
    d = client.get("/api/order?scenario=psu-fail").json()
    assert (d["scenario"], d["buildId"]) == ("psu-fail", "edge2")
    rows = {r["buildId"]: (r["twoSuppliesC"], r["oneSupplyC"]) for r in d["supplyRows"]}
    assert rows == {"edge2": (55, 50), "telco": (45, 45), "inference": (50, 50),
                    "inference-sas": (45, 45), "nvme": (35, 35)}
    assert client.get("/api/order?scenario=nope").status_code == 404
