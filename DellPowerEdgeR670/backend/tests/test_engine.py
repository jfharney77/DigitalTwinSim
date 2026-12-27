"""Invariants for the PowerEdge R670 lane-budget engine."""

from __future__ import annotations

import hashlib
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    DRIVE_LANES,
    LANES_PER_SOCKET,
    NIC_GBPS,
    PLACEMENTS,
    RISERS,
    buildable,
    devices,
    flow,
    link_gbps,
    loads,
    order,
    simulate,
)
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["pick-chassis", "pick-riser", "pick-cpus", "map-lanes", "verdict", "run-read", "add-second-nic",
          "stripe-both", "done"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)


def _phase(p):
    return next(s for s in simulate() if s.phase == p)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as m

    assert_engine_is_pure(m)


def test_pcie5_x4_arithmetic():
    assert link_gbps(4) == pytest.approx(32 * 4 * 128 / 130 / 8)
    assert round(link_gbps(4), 2) == 15.75
    assert round(link_gbps(16), 2) == 63.02


def test_lane_conservation_per_socket():
    """Every device is counted on exactly one socket, and the per-socket
    sums add up to the order's demand."""
    for s in simulate():
        if s.sockets_fitted == 2:
            assert sum(l.demand for l in s.loads) == s.lanes_demand
            for l in s.loads:
                assert l.spare == l.supply - l.demand
                assert l.demand_known <= l.demand


def test_a_buildable_order_never_exceeds_supply():
    for front in (0, 8, 16, 20):
        for rear in (0, 2):
            for riser in RISERS:
                for sockets in (1, 2):
                    st = order(front, rear, riser, sockets, 1)
                    if st.buildable:
                        assert all(l.demand <= l.supply == LANES_PER_SOCKET for l in st.loads)
                        assert not st.dark_devices


def test_the_worked_example_lane_sums():
    assert _phase("pick-riser").lanes_demand == 22 * 4 + 2 * 16 + 16 == 136
    assert _phase("add-second-nic").lanes_demand == 152
    v = _phase("verdict")
    assert v.lanes_supply == 176 and v.buildable
    assert [l.demand for l in v.loads] == [76, 60]


def test_one_socket_lists_the_dark_devices_by_name():
    st = order(20, 2, "rc5", 1, 1)
    assert not st.buildable
    assert "slot-1" in st.dark_devices
    assert len([d for d in st.dark_devices if "bay" in d]) == 11
    assert st.served_gbps > 0  # what is left still serves through OCP A


def test_unpublished_drive_sockets_stay_none():
    for d in devices(20, 2, "rc6"):
        if d.kind == "nvme":
            assert d.socket is None and d.socket_basis == "unpublished" and d.lanes == DRIVE_LANES
        else:
            assert d.socket is not None and d.socket_basis == "third-party"


def test_drive_ceiling_is_the_sum_of_link_ceilings():
    r = _phase("run-read")
    assert r.drive_ceiling_gbps == round(22 * link_gbps(DRIVE_LANES), 2)
    assert r.network_ceiling_gbps == NIC_GBPS
    assert r.served_gbps == min(r.drive_ceiling_gbps, r.network_ceiling_gbps)
    assert round(r.drive_to_network_ratio) == 7


def test_striped_crosses_half_with_one_card_and_with_two():
    one, two = order(20, 2, "rc5", 2, 1, "striped"), order(20, 2, "rc6", 2, 2, "striped")
    assert one.cross_socket_percent == two.cross_socket_percent == 50.0
    assert (one.served_gbps, one.cross_socket_gbps) == (NIC_GBPS, NIC_GBPS / 2)
    assert (two.served_gbps, two.cross_socket_gbps) == (2 * NIC_GBPS, NIC_GBPS)
    assert not one.idle_drives and not two.idle_drives


def test_aligned_with_two_cards_and_local_with_one_cross_nothing():
    aligned = order(20, 2, "rc6", 2, 2, "aligned")
    assert aligned.cross_socket_gbps == 0 and aligned.served_gbps == 2 * NIC_GBPS
    assert not aligned.idle_drives
    local = order(20, 2, "rc5", 2, 1, "local")
    assert local.cross_socket_gbps == 0 and local.served_gbps == NIC_GBPS


def test_local_reports_the_other_processors_drives_as_idle():
    st = order(20, 2, "rc5", 2, 1, "local")
    assert st.idle_drives == [d.id for d in st.devices if d.kind == "nvme" and d.assumed_socket == 1]
    assert len(st.idle_drives) == 11
    assert st.drive_ceiling_gbps == round(11 * link_gbps(DRIVE_LANES), 2) > NIC_GBPS


def test_one_aligned_card_is_the_local_case():
    a, b = (order(20, 2, "rc5", 2, 1, p).model_dump(exclude={"placement"}) for p in ("aligned", "local"))
    assert a == b


def test_crossing_never_exceeds_served_under_any_placement():
    for front in (0, 1, 8, 16, 20):
        for rear in (0, 2):
            for riser in RISERS:
                for sockets in (1, 2):
                    for nics in range(1, 3 if riser == "rc6" else 2):
                        for placement in PLACEMENTS:
                            if placement == "local" and nics == 2 and sockets == 2:
                                with pytest.raises(ValueError):
                                    order(front, rear, riser, sockets, nics, placement)
                                continue
                            st = order(front, rear, riser, sockets, nics, placement)
                            assert 0 <= st.cross_socket_gbps <= st.served_gbps <= st.network_ceiling_gbps
                            assert st.served_gbps <= st.drive_ceiling_gbps or st.served_gbps == 0
                            if placement != "striped":
                                assert st.cross_socket_gbps == 0


def test_the_trace_shows_one_card_then_two_aligned_then_two_striped():
    r, two, striped = _phase("run-read"), _phase("add-second-nic"), _phase("stripe-both")
    assert (r.placement, r.cross_socket_percent, r.cross_socket_gbps) == ("striped", 50.0, 25.0)
    assert (two.placement, two.cross_socket_gbps, two.network_ceiling_gbps) == ("aligned", 0.0, 2 * NIC_GBPS)
    assert (striped.placement, striped.served_gbps, striped.cross_socket_gbps) == ("striped", 100.0, 50.0)
    assert [d.id for d in two.devices] == [d.id for d in striped.devices]


def test_no_sentence_says_a_second_card_alone_stops_the_crossing():
    """Any sentence about two cards that says nothing crosses must also say
    what the placement is."""
    import re

    from app.anatomy import ANATOMY as anatomy
    from app.catalog import CATALOG
    from app.leveling import registry
    from app.tour import TOUR_RESPONSE
    from app.usecases import USE_CASES

    texts = [v for variants in registry().values() for v in variants.values()]
    texts += [s.description for s in simulate()] + [s.script for s in TOUR_RESPONSE.tour.steps]
    texts += [anatomy.overview] + [u.summary for u in USE_CASES] + [c.blurb for c in CATALOG]
    second = re.compile(r"(second|two|each) (network |OCP )?(card|NIC)|card on each|NIC per socket", re.I)
    stops = re.compile(r"nothing (has to )?cross|crosses nothing|0 ?GB/s|0%|0 cross", re.I)
    condition = re.compile(r"serv|send|own|align|local|kept|striped|arrange", re.I)
    for text in texts:
        for sentence in re.split(r"(?<=[.])\s+", text):
            if second.search(sentence) and stops.search(sentence):
                assert condition.search(sentence), sentence


def test_flow_with_no_nic_serves_nothing():
    f = flow(devices(20, 2, "rc5"), ())
    assert f.served == 0 and f.cross == 0


def test_loads_and_buildable_with_no_sockets():
    devs = devices(20, 2, "rc5")
    assert loads(devs, 0) == [] and not buildable(devs, 0)


def test_order_rejects_impossible_asks():
    with pytest.raises(ValueError):
        order(20, 2, "rc5", 2, 2)  # RC5 has one OCP slot
    with pytest.raises(ValueError):
        order(20, 2, "rc9", 2, 1)
    with pytest.raises(ValueError):
        order(20, 2, "rc6", 2, 2, "local")
    with pytest.raises(ValueError):
        order(20, 2, "rc5", 2, 1, "scattered")  # type: ignore[arg-type]


def test_the_default_trace_is_pinned():
    rows = [
        (s.step, s.phase, s.lanes_supply, s.lanes_demand, [l.demand for l in s.loads], s.buildable,
         s.drive_ceiling_gbps, s.network_ceiling_gbps, s.served_gbps, s.cross_socket_gbps)
        for s in simulate()
    ]
    assert hashlib.sha256(json.dumps(rows).encode()).hexdigest() == PINNED, rows


PINNED = "0e7f3128d5fe71132d8b9196133ca7dac34ed590321dff34f200921b039f68bb"
