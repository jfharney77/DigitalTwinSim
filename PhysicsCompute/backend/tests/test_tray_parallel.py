"""The XE9712's trays hang side by side between the supply and return
manifolds (TI-127): one inlet for all, the flow divided among them, and the
rack return their flow-weighted mix."""

from __future__ import annotations

import pytest

from app.anatomy import XE9712
from app.constants import value as C
from app.engine import simulate, tray_flows, water_density
from app.models import Scenario, SimEvent
from app.presets import GUIDED_SCENARIOS, TRAINING, XE9712_FULL

GUIDED = {p.id: p.scenario for p in GUIDED_SCENARIOS}
_UNRESTRICTED = [g.scenario for g in GUIDED_SCENARIOS if g.scenario.config.product == "xe9712"]


def _run(*events: SimEvent, duration_s: int = 900):
    return simulate(Scenario(
        config=XE9712_FULL, workload=TRAINING, duration_s=duration_s, events=list(events),
    ))[0]


@pytest.mark.parametrize("scenario", _UNRESTRICTED, ids=lambda s: f"{s.duration_s}s")
def test_with_no_restriction_every_tray_reads_alike(scenario) -> None:
    for s in simulate(scenario)[0]:
        assert len(set(s.seat_inlet_c)) == 1, s.t
        assert len(set(s.seat_headroom_c)) == 1, s.t
        assert s.gpu_temp_hot_c == s.gpu_temp_cool_c, s.t
        assert len({s.region_temps[f"tray-{i}"] for i in range(4)}) == 1, s.t


def test_the_heat_books_still_close() -> None:
    supply, flow = XE9712_FULL.coolant_supply_c, XE9712_FULL.coolant_flow_lpm
    last = _run(SimEvent(at_s=0, action="restrict-tray", index=5))[-1]
    assert last.liquid_watts + last.air_watts == pytest.approx(last.dc_power_w, abs=0.2)
    # Fifteen time constants on, the return has reached its target.
    assert flow / 60.0 * water_density(supply) * C("water_cp") * (last.coolant_return_c - supply) == pytest.approx(
        last.liquid_watts, rel=1e-3)


@pytest.mark.parametrize("n,restricted", [(18, set()), (18, {3}), (18, {0, 9, 17}), (4, {0, 1, 2, 3})])
def test_the_tray_flows_add_to_the_pumps_flow(n, restricted) -> None:
    flows = tray_flows(2.0, n, restricted)
    assert sum(flows) == pytest.approx(2.0)
    if 0 < len(restricted) < n:
        for p in restricted:
            assert flows[p] == pytest.approx(C("restricted_flow_fraction") * 2.0 / n)
    else:
        assert flows == [2.0 / n] * n


@pytest.mark.parametrize("tray", [0, 7, 17])
def test_restricting_one_tray_changes_that_tray_most(tray) -> None:
    plain = _run()
    cut = _run(SimEvent(at_s=300, action="restrict-tray", index=tray))
    moved = [abs(a - b) for a, b in zip(cut[-1].seat_headroom_c, plain[-1].seat_headroom_c)]
    assert max(range(18), key=moved.__getitem__) == tray
    assert moved[tray] > 20.0
    assert all(m < 1.0 for p, m in enumerate(moved) if p != tray)


def test_the_map_shows_the_restricted_tray_wherever_it_sits() -> None:
    # 18 trays, four drawn blocks: each block stands for its quarter.
    for tray in range(18):
        last = _run(SimEvent(at_s=0, action="restrict-tray", index=tray))[-1]
        temps = [last.region_temps[f"tray-{i}"] for i in range(4)]
        odd = [i for i in range(4) if temps[i] > min(temps) + 10]
        assert odd == [tray * 4 // 18], tray


def test_no_served_string_says_the_return_side_runs_hottest() -> None:
    served = [XE9712.model_dump_json()] + [p.model_dump_json() for p in GUIDED_SCENARIOS]
    for text in served:
        for phrase in ("return-side", "supply-side", "Trays nearer the return",
                       "nearest the end of the loop"):
            assert phrase not in text
