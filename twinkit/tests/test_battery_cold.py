"""The cold pack model (twinkit/battery/cold.py, DCI-218)."""

from __future__ import annotations

import pytest

from twinkit.battery import cold

MODEL = cold.PackModel(capacity_ah=cold.capacity_from_wh(53.5))


def test_capacity_gives_the_nameplate_energy():
    assert MODEL.capacity_ah == pytest.approx(4.764, abs=0.001)
    assert cold.remaining_wh(MODEL, 1.0) == pytest.approx(53.5)
    assert cold.remaining_wh(MODEL, 0.0) == 0.0


def test_resistance_rises_about_twenty_three_fold_in_the_cells():
    # DCI-218 writes exp(4209.8 x 0.000742) = 18.76; it is 22.7, and the
    # item's own resistance table (2.064 ohm at -29 °C) uses 22.7.
    cells = lambda t: cold.resistance(MODEL, t) - MODEL.r_fixed_ohm  # noqa: E731
    assert cells(-29.0) / cells(25.0) == pytest.approx(22.71, abs=0.02)


def test_cutoff_binds_before_collapse_everywhere_on_the_curve():
    for i in range(101):
        assert MODEL.v_cut > cold.open_circuit_v(MODEL, i / 100) / 2


def test_current_is_the_stable_root():
    voc, r = 12.6, 0.11
    i = cold.current_for(voc, r, 17.0)
    assert (voc - i * r) * i == pytest.approx(17.0)
    assert voc - i * r > voc / 2
    assert cold.current_for(voc, 2.064, 26.0) is None


def test_no_step_delivers_more_than_is_available():
    for temp in (-29.0, -20.0, 0.0, 25.0):
        for soc in (0.1, 0.5, 1.0):
            state = cold.PackState(soc, temp)
            limit = cold.p_avail(MODEL, state)
            _, over = cold.step(MODEL, state, limit * 1.01, temp, 0.0, 1.0)
            assert over.limit and over.delivered_wh == 0 and over.current_a == 0
            _, under = cold.step(MODEL, state, limit * 0.99, temp, 0.0, 1.0)
            assert not under.limit and under.terminal_v >= MODEL.v_cut


def test_cooling_closed_form_matches_the_stepped_pack():
    state = cold.PackState(1.0, 30.0)
    for _ in range(1800):
        state, _ = cold.step(MODEL, state, 0.0, -29.0, 0.0, 1.0)
    assert state.temp_c == pytest.approx(cold.cooled(MODEL, 30.0, -29.0, 1800), abs=0.05)
    assert state.soc == 1.0


def test_charge_is_refused_below_the_limit():
    cold_pack = cold.PackState(0.2, -0.1)
    after, wh, why = cold.charge(MODEL, cold_pack, 45.0, 3600)
    assert after == cold_pack and wh == 0.0 and why == "charge refused, pack too cold"
    after, wh, why = cold.charge(MODEL, cold.PackState(0.2, 0.0), 45.0, 600)
    assert wh > 0 and why == "" and after.soc > 0.2


def test_the_step_is_fine_enough():
    coarse = cold.discharge(MODEL, 17.0, -29.0, start_temp_c=30.0, dt_s=1.0)
    fine = cold.discharge(MODEL, 17.0, -29.0, start_temp_c=30.0, dt_s=0.1)
    assert coarse.hours == pytest.approx(fine.hours, rel=1e-3)
