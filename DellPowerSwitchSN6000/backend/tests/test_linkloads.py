"""DCI-291: per-link loads for the healthy trace, and where the pauses land.

The loads are chosen, so the tests hold them to the trace's own totals. The
route is new and the trace is not touched; the last tests pin both.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.linkloads as linkloads_module
from app.engine import HOT_LINK, TRAFFIC_PHASES, simulate
from app.leveling import leveled
from app.linkloads import BUNDLE_TBPS, DEMAND_LEAF, link_loads, loads_for, paused_for
from app.main import app
from app.scenarios import UPLINK_TBPS
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
TRACE = simulate()
STEPS = link_loads().steps
BY_PHASE = {s.phase: s for s in STEPS}


def test_the_module_is_pure():
    assert_engine_is_pure(linkloads_module)


def test_one_entry_per_trace_step_and_none_before_traffic():
    assert [s.step for s in STEPS] == [s.step for s in TRACE]
    for state, entry in zip(TRACE, STEPS):
        assert entry.phase == state.phase
        if state.phase in TRAFFIC_PHASES:
            assert len(entry.link_load_percent) == 8
        else:
            assert entry.link_load_percent == {} and entry.demand is None
            assert entry.pfc_paused_links == [] and entry.total_tbps == 0


def test_rule_1_the_busiest_line_is_the_traces_peak():
    for state, entry in zip(TRACE, STEPS):
        if state.phase in TRAFFIC_PHASES:
            assert max(entry.link_load_percent.values()) == state.peak_link_percent
        if state.hot_link:
            assert entry.link_load_percent[state.hot_link] == state.peak_link_percent
            assert state.hot_link == HOT_LINK


def test_rule_2_the_loads_close_on_fabric_tbps():
    assert BUNDLE_TBPS == UPLINK_TBPS == 8 * 0.8
    sums = {}
    for state, entry in zip(TRACE, STEPS):
        if state.phase not in TRAFFIC_PHASES:
            continue
        total = sum(entry.link_load_percent.values())
        sums[state.phase] = total
        assert abs(total * BUNDLE_TBPS / 100 - state.fabric_tbps) < 0.5
        assert entry.total_tbps == round(total * BUNDLE_TBPS / 100, 2)
    assert sums == {"collective": 281, "congestion": 375, "reroute": 484, "steady": 453}


def test_rule_3_the_demand_into_leaf_2_is_conserved_across_the_reroute():
    hot, after = BY_PHASE["congestion"].demand, BY_PHASE["reroute"].demand
    assert hot.leaf == after.leaf == DEMAND_LEAF
    assert [p.percent for p in hot.parts] == [98, 44]
    assert [p.percent for p in after.parts] == [71, 71]
    assert hot.total_percent == after.total_percent == 142
    assert [p.spine for p in hot.parts] == ["spine-s1", "spine-s2"]


def test_rule_4_pauses_land_upstream_and_only_under_congestion():
    for state, entry in zip(TRACE, STEPS):
        if state.pfc_pauses_per_sec:
            assert entry.pfc_paused_links == [
                "leaf-l1:spine-s1", "leaf-l3:spine-s1", "leaf-l4:spine-s1"
            ]
            assert HOT_LINK not in entry.pfc_paused_links
        else:
            assert entry.pfc_paused_links == []
    assert paused_for("reroute") == []


def test_acceptance_shapes():
    hot = BY_PHASE["congestion"].link_load_percent
    assert max(hot, key=hot.get) == HOT_LINK
    assert hot["leaf-l2:spine-s2"] < hot[HOT_LINK] / 2
    spread = BY_PHASE["reroute"].link_load_percent.values()
    assert max(spread) - min(spread) <= 15
    # The pause's price: the other six lines carry less under congestion
    # than after the reroute.
    for link, pct in BY_PHASE["reroute"].link_load_percent.items():
        if not link.startswith(DEMAND_LEAF):
            assert hot[link] < pct


def test_every_link_is_a_real_leaf_spine_pair():
    from app.anatomy import ANATOMY

    ids = {r.id for r in ANATOMY.regions}
    for link in loads_for("steady"):
        leaf, spine = link.split(":")
        assert leaf in ids and spine in ids


def test_the_notes_are_leveled_and_point_at_the_bar():
    by_level = {
        level: {s.phase: s.note for s in leveled(link_loads(), level).steps}
        for level in (1, 2, 3, 4, 5)
    }
    for phase in ("congestion", "reroute"):
        texts = [by_level[level][phase] for level in (1, 2, 3, 4, 5)]
        assert len(set(texts)) == 5
        assert len(texts[0]) > len(texts[4])
        assert "bar beside rack 2" in texts[2]
    assert "98" in by_level[3]["congestion"] and "71 / 71" in by_level[3]["reroute"]


def test_the_route():
    r = client.get("/api/linkloads")
    assert r.status_code == 200
    body = r.json()
    assert body["bundleTbps"] == 6.4 and body["demandLeaf"] == "leaf-l2"
    step = body["steps"][6]
    assert step["linkLoadPercent"]["leaf-l2:spine-s1"] == 98
    assert step["pfcPausedLinks"] == ["leaf-l1:spine-s1", "leaf-l3:spine-s1", "leaf-l4:spine-s1"]
    assert step["demand"]["totalPercent"] == 142
    assert client.get("/api/linkloads?level=1").json()["steps"][6]["note"] != step["note"]


def test_the_healthy_trace_did_not_gain_a_field():
    """The loads are beside the trace, not in it."""
    body = client.get("/api/fabric").json()
    for step in body["trace"]:
        assert "linkLoadPercent" not in step and "pfcPausedLinks" not in step
