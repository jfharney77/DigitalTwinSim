"""Full-trace invariants, plus the R760xa's own: the rise identity, the
wiring counts and the supply check."""

from __future__ import annotations

import pytest

from app.anatomy import anatomy_for
from app.builds import (
    BUILDS,
    DW_SLOTS,
    MAX_DW,
    MAX_SW_A2,
    REAR_SLOTS,
    SW_SLOTS,
    peers,
)
from app.engine import (
    CFM_TO_M3S,
    GPU_ZONE_CFM_FULL,
    RHO_CP,
    inlet_rise_c,
    response,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["racked", "power", "post", "gpuinit", "load", "sustained", "done"]


@pytest.mark.parametrize("build_id", list(BUILDS))
def test_trace_invariants(build_id):
    profile = TraceProfile(phases=PHASE_ORDER, anatomy=anatomy_for(build_id))
    assert_trace_invariants(simulate(build_id), profile)
    assert_deterministic(lambda: simulate(build_id))


def test_engine_is_pure():
    import app.builds
    import app.engine
    import app.limits
    import app.matrix

    for module in (app.engine, app.builds, app.limits, app.matrix):
        assert_engine_is_pure(module)


@pytest.mark.parametrize("build_id", list(BUILDS))
def test_rise_equals_the_closed_form_on_every_step(build_id):
    """rise = front GPU watts / (rho cp Q). Rear cards sit behind the
    processors, so they are not in the sum."""
    build = BUILDS[build_id]
    for s in simulate(build_id):
        front = sum(w for f, w in zip(build.fitted, s.gpu_watts) if f.front)
        assert s.front_gpu_watts == front
        want = 0.0 if front == 0 else front / (RHO_CP * s.gpu_zone_cfm * CFM_TO_M3S)
        assert s.processor_inlet_above_room_c == pytest.approx(want, abs=0.05)
        assert s.processor_inlet_above_room_c >= 0
        assert s.gpu_zone_cfm == GPU_ZONE_CFM_FULL * s.fan_percent / 100


@pytest.mark.parametrize("build_id", list(BUILDS))
def test_rise_is_zero_until_gpuinit_and_peaks_in_sustained(build_id):
    trace = simulate(build_id)
    first = next(i for i, s in enumerate(trace) if s.phase == "gpuinit")
    assert all(s.processor_inlet_above_room_c == 0 for s in trace[:first])
    assert all(not any(s.gpu_watts) for s in trace[:first])
    assert trace[first].processor_inlet_above_room_c > 0
    peak = max(s.processor_inlet_above_room_c for s in trace)
    assert max(s.processor_inlet_above_room_c for s in trace if s.phase == "sustained") == peak
    assert all(s.processor_inlet_above_room_c < peak for s in trace if s.phase != "sustained")


def test_rise_grows_with_gpu_watts_at_a_fixed_airflow():
    values = [inlet_rise_c(w, 150) for w in (0, 100, 700, 1400)]
    assert values == sorted(values) and len(set(values)) == len(values)
    assert inlet_rise_c(1400, 150) == pytest.approx(17.05, abs=0.01)


def test_card_counts_are_the_manuals():
    assert MAX_DW == 4 == len(DW_SLOTS)
    assert MAX_SW_A2 == 12 == len(SW_SLOTS) + len(REAR_SLOTS)
    assert len(BUILDS["dw4"].fitted) == 4
    assert len(BUILDS["sw12"].fitted) == 12


@pytest.mark.parametrize("build_id", list(BUILDS))
def test_no_card_sits_in_a_slot_the_configuration_does_not_have(build_id):
    build = BUILDS[build_id]
    slots = [f.slot for f in build.fitted]
    assert len(slots) == len(set(slots)) == build.count
    assert set(slots) <= set(build.slots)
    assert all(len(s.gpu_watts) == build.count for s in simulate(build_id))


def test_slot_fill_order_and_processors():
    assert [f.slot for f in BUILDS["dw2"].fitted] == [31, 36]
    assert [f.slot for f in BUILDS["dw2-bridge"].fitted] == [31, 33]
    assert [f.cpu for f in BUILDS["dw4"].fitted] == [2, 1, 2, 1]


@pytest.mark.parametrize("build_id, total, cross, bridged", [
    ("dw4", 6, 4, 0),
    ("dw4-bridge", 6, 4, 2),
    ("dw2", 1, 1, 0),
    ("dw2-bridge", 1, 0, 1),
    ("sw12", 66, 36, 0),
])
def test_peer_pairs_are_counted_from_the_wiring(build_id, total, cross, bridged):
    assert tuple(peers(BUILDS[build_id])) == (total, cross, bridged)
    last = simulate(build_id)[-1]
    assert (last.peer_pairs_total, last.peer_pairs_cross_socket, last.peer_pairs_bridged) == (total, cross, bridged)
    assert last.peer_bytes_cross_socket == pytest.approx(cross / total, abs=0.001)


def test_a_bridge_never_removes_a_cross_socket_pair():
    assert peers(BUILDS["dw4"]).cross_socket == peers(BUILDS["dw4-bridge"]).cross_socket


def test_rear_cards_do_not_warm_the_processors():
    sustained = next(s for s in simulate("sw12") if s.phase == "sustained")
    assert sum(sustained.gpu_watts) == 720
    assert sustained.front_gpu_watts == 480


@pytest.mark.parametrize("build_id", list(BUILDS))
def test_supply_check(build_id):
    rating = BUILDS[build_id].supply.rating_w
    for s in simulate(build_id):
        assert s.one_supply_covers == (s.power_watts <= rating)
        assert s.power_watts <= 2 * rating, "the pair together carries every step"


def test_only_the_low_line_build_loses_redundancy():
    lost = {b for b in BUILDS if not all(s.one_supply_covers for s in simulate(b))}
    assert lost == {"dw4-lowline"}


def test_flow_sensitivity_falls_with_airflow():
    points = response("dw4").flow_sensitivity
    rises = [p.rise_c for p in points]
    assert rises == sorted(rises, reverse=True)
    assert [p.rise_c for p in points if p.cfm == GPU_ZONE_CFM_FULL] == [17.0]
