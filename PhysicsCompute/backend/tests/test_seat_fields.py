"""DCI-096: the two per-seat fields the system map draws from.

``seat_inlet_c`` is the air (or coolant) each position is cooled by and
``seat_headroom_c`` the degrees its die has left below ``gpu_throttle_c``.
Both were locals of the engine's thermal loop; these tests hold them to the
identities the loop computes, on every tick, for all three products. That no
older field moved is the golden store's job (``test_golden.py``): the
re-pin for this item reported ``seatInletC`` and ``seatHeadroomC`` as the only
fields that differ.
"""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import simulate
from app.models import Environment, Scenario, SimEvent, SystemConfig, Workload
from app.presets import GUIDED_SCENARIOS

GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}
FULL = Workload(gpu_pct=100, cpu_pct=50, data_feed_pct=100)


def _positions(scenario: Scenario) -> int:
    cfg = scenario.config
    if cfg.product == "xe7745":
        return cfg.pcie_gpus
    return 1 if cfg.product == "xe9680" else cfg.trays


@pytest.mark.parametrize("sid", sorted(GUIDED))
def test_both_lists_have_one_entry_per_position_on_every_tick(sid: str) -> None:
    scenario = GUIDED[sid]
    trace, _, _ = simulate(scenario)
    n = _positions(scenario)
    for s in trace:
        assert len(s.seat_inlet_c) == n, s.t
        assert len(s.seat_headroom_c) == n, s.t


def test_xe7745_seat_air_is_inlet_plus_the_slot_preheat_on_every_tick() -> None:
    """Spec step 2: ``seat_inlet_c[p] == inlet + p x 1.1``, through a change
    of room temperature part way."""
    scenario = GUIDED["positional"].model_copy(update={
        "events": [SimEvent(at_s=120, action="set-inlet", value=24.0)],
        "duration_s": 300,
    })
    first = scenario.environment.inlet_c
    assert first == 30.0 and C("positional_preheat_c") == 1.1
    trace, _, _ = simulate(scenario)
    seen = set()
    for s in trace:
        assert s.powered_on
        inlet = s.seat_inlet_c[0]
        seen.add(inlet)
        assert inlet == (first if s.t < 120 else 24.0), s.t
        for p, air in enumerate(s.seat_inlet_c):
            assert air == round(inlet + p * 1.1, 2), (s.t, p)
    assert seen == {30.0, 24.0}


@pytest.mark.parametrize("sid", sorted(GUIDED))
def test_headroom_is_the_throttle_line_minus_the_die_on_every_tick(sid: str) -> None:
    """Spec step 2: ``seat_headroom_c[p] == 90 - t_gpu[p]`` to rounding. The
    die is on the wire twice: the hottest and coolest positions to two
    decimals, and (XE7745, XE9680) each position's region to one."""
    scenario = GUIDED[sid]
    limit = C("gpu_throttle_c")
    assert limit == 90
    trace, _, _ = simulate(scenario)
    product = scenario.config.product
    for s in trace:
        assert min(s.seat_headroom_c) == pytest.approx(limit - s.gpu_temp_hot_c, abs=1e-9), s.t
        assert max(s.seat_headroom_c) == pytest.approx(limit - s.gpu_temp_cool_c, abs=1e-9), s.t
        if product == "xe7745":
            for p, room in enumerate(s.seat_headroom_c):
                assert room == pytest.approx(limit - s.region_temps[f"gpu-{p}"], abs=0.0501), (s.t, p)
        elif product == "xe9680":
            assert s.seat_headroom_c[0] == pytest.approx(limit - s.region_temps["hgx"], abs=0.0501), s.t


def test_headroom_goes_negative_above_the_line() -> None:
    trace, _, _ = simulate(GUIDED["positional"])
    assert trace[18].gpu_temp_hot_c > 90
    assert trace[18].seat_headroom_c[7] == -0.31


def test_xe9680_has_one_shared_seat_at_inlet_plus_the_board_preheat() -> None:
    scenario = Scenario(
        config=SystemConfig(product="xe9680"), workload=FULL,
        environment=Environment(inlet_c=22), duration_s=200,
    )
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert s.seat_inlet_c == [22 + C("hgx_preheat_c")], s.t


def test_the_rack_reports_the_local_coolant_from_supply_side_to_return() -> None:
    scenario = GUIDED["populate"]
    assert scenario.config.product == "xe9712"
    trace, _, _ = simulate(scenario)
    warmed = 0
    for s in trace:
        if not s.powered_on:
            continue
        seats = s.seat_inlet_c
        assert seats == sorted(seats), s.t
        assert seats[-1] == pytest.approx(s.coolant_return_c, abs=1e-9), s.t
        assert seats[0] >= s.coolant_supply_c - 1e-9, s.t
        warmed += seats[-1] > seats[0]
    assert warmed > 0


def test_a_restricted_tray_reports_its_starved_cold_plate() -> None:
    base = GUIDED["populate"].model_copy(update={"duration_s": 120, "events": []})
    cut = base.model_copy(update={
        "events": [SimEvent(at_s=0, action="restrict-tray", index=3)],
    })
    plain, _, _ = simulate(base)
    starved, _, _ = simulate(cut)
    # The same tick's loop, so the only difference at tray 3 is the 32 K the
    # engine adds to a starved plate; later ticks diverge as the tray heats.
    assert starved[1].seat_inlet_c[3] == pytest.approx(plain[1].seat_inlet_c[3] + 32.0, abs=0.02)
    assert starved[1].seat_inlet_c[2] == pytest.approx(plain[1].seat_inlet_c[2], abs=0.02)


def test_a_dark_server_reports_room_air_with_no_preheat() -> None:
    scenario = GUIDED["positional"].model_copy(update={
        "duration_s": 60,
        "events": [SimEvent(at_s=10, action="kill-psu", index=i) for i in range(4)],
    })
    trace, _, _ = simulate(scenario)
    dark = [s for s in trace if not s.powered_on]
    assert dark, "killing every PSU should turn the server off"
    # The tick that loses power still ran its thermal loop with the preheat;
    # every tick after it is dark from the start.
    assert len(dark) > 1
    for s in dark[1:]:
        assert s.seat_inlet_c == [30.0] * 8, s.t
        assert len(s.seat_headroom_c) == 8


def test_the_settled_positional_frame_reads_as_the_spec_table() -> None:
    """DCI-096's table at t = 300 s, the frame the drawing is specified on."""
    trace, _, _ = simulate(GUIDED["positional"])
    s = trace[300]
    assert s.seat_inlet_c == [30.0, 31.1, 32.2, 33.3, 34.4, 35.5, 36.6, 37.7]
    assert s.seat_headroom_c[:6] == [6.0, 4.9, 3.8, 2.7, 1.6, 0.5]
    assert [s.region_temps[f"gpu-{p}"] for p in range(8)] == [
        84.0, 85.1, 86.2, 87.3, 88.4, 89.5, 87.9, 86.3]
    assert [round(c, 3) for c in s.clock_by_position] == [1, 1, 1, 1, 1, 1, 0.98, 0.959]
    # The card that paints hottest is not one of the two that are paying.
    hottest = max(range(8), key=lambda p: s.region_temps[f"gpu-{p}"])
    assert hottest == 5 and s.clock_by_position[5] == 1.0
    assert trace[900].seat_headroom_c == s.seat_headroom_c
