"""The energy pack's life (DCI-363): the model's own identities, the catalog
spec's tables, and a comparison with ``tools/pack_tables.py``, which shares no
code with ``app/pack.py`` (Runge-Kutta against a closed form; a continuous
learn cycle against a weekly calendar)."""

from __future__ import annotations

import importlib.util
from math import sqrt
from pathlib import Path

import pytest

import app.pack as pack
from app.engine import PACK_AGED_FRACTION, PACK_NEW_J, SAVE_WATTS, arm_threshold_joules
from app.leveling import leveled
from app.main import app
from app.pack import (
    CHART,
    FAST_FADING,
    GUARD,
    JUST_ENOUGH,
    PACK_LIFE,
    REFERENCE,
    accel,
    best_fixed_voltage,
    break_even_guard,
    capacitance,
    esr,
    fade_limit,
    fixed_life_years,
    forecast_replacement,
    ideal_joules,
    least_voltage,
    pack_life,
    pack_trajectory,
    usable_at,
    usable_joules,
)
from twinkit.testing import assert_engine_is_pure

ARM = arm_threshold_joules()
# One learn cycle, in years, and the half-unit of the two-decimal rounding the
# served lives carry.
STEP_Y = pack.LEARN_DAYS * 24 / 8760.0
ROUND_Y = 0.005
TOOL = Path(__file__).resolve().parents[3] / "tools" / "pack_tables.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("pack_tables", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def tables(tool):
    return tool.tables()


def test_pack_module_is_pure():
    assert_engine_is_pure(pack, also_ban=("random",))


# --- Usable energy ---------------------------------------------------------


def test_usable_energy_of_a_new_pack_is_the_catalog_table():
    got = [round(usable_at(0.0, v)) for v in (2.7, 2.5, 2.3, 2.1)]
    assert got == [787, 649, 522, 406]


def test_lemma_1_no_resistance_gives_the_textbook_energy():
    for v in (2.1, 2.4, 2.7):
        ideal = 0.9 * 0.5 * 75.0 * ((2 * v) ** 2 - 2.0**2)
        assert ideal_joules(150.0, v) == pytest.approx(ideal)
        assert usable_joules(150.0, 0.0, v) == pytest.approx(ideal)
        assert usable_joules(150.0, 1e-9, v) == pytest.approx(ideal, rel=1e-6)


def test_resistance_only_ever_costs_energy():
    for v in (2.1, 2.4, 2.7):
        last = ideal_joules(150.0, v)
        for mohm in (1, 5, 14, 28, 60, 120):
            e = usable_joules(150.0, mohm / 1000.0, v)
            assert e < last
            last = e


def test_usable_energy_rises_with_voltage_and_with_capacitance():
    volts = [2.0 + 0.01 * k for k in range(71)]
    for f in (0.0, 1.0, 3.0):
        es = [usable_at(f, v) for v in volts]
        assert all(b >= a for a, b in zip(es, es[1:]))
    assert usable_joules(160.0, 0.014, 2.5) > usable_joules(150.0, 0.014, 2.5)


def test_a_stack_at_the_cut_off_delivers_nothing():
    # Charged to the converter's minimum input, the first amp takes the
    # input under it.
    assert usable_joules(150.0, 0.014, 1.0) == 0.0
    # Past the maximum-power limit no current solves the circuit at all:
    # V^2 < 4 R P_in.
    r_cell = (5.4**2 / (4 * SAVE_WATTS / 0.9)) / 2 * 1.01
    assert usable_joules(150.0, r_cell, 2.7) == 0.0


def test_the_maximum_power_cut_off_takes_over_from_the_converter_floor():
    # With a stack resistance above Vmin^2 / P_in (0.24 ohm here) the
    # maximum-power point sits above the converter's minimum input, and the
    # run ends there. The closed form has to agree with a direct sum.
    r_cell = 0.15
    r_s, c_s, p_in = 2 * r_cell, 75.0, SAVE_WATTS / 0.9
    assert sqrt(r_s * p_in) > REFERENCE.v_min_stack
    v, t, dt = 5.4, 0.0, 0.0005
    while v * v >= 4 * r_s * p_in:
        i = (v - sqrt(v * v - 4 * r_s * p_in)) / (2 * r_s)
        v -= i / c_s * dt
        t += dt
    assert usable_joules(150.0, r_cell, 2.7) == pytest.approx(SAVE_WATTS * t, rel=2e-3)


def test_loss_at_the_low_end_is_the_spec_figure():
    # 8.3 A at a 2.0 V input, 1.9 W in the 28 milliohm stack, 12 % of the load.
    amps = (SAVE_WATTS / 0.9) / 2.0
    assert amps == pytest.approx(8.33, abs=0.01)
    assert amps**2 * 0.028 == pytest.approx(1.94, abs=0.01)
    assert amps**2 * 0.028 / (SAVE_WATTS / 0.9) == pytest.approx(0.117, abs=0.001)


# --- Ageing ----------------------------------------------------------------


def test_calibration_of_the_temperature_step():
    assert REFERENCE.temp_doubling_c == pytest.approx(6.82, abs=0.005)
    # 1,500 h at 65 C is ten years at 25 C.
    assert 1500.0 / accel(25.0, 2.7) == pytest.approx(87_600.0)
    assert accel(65.0, 2.7) == pytest.approx(1.0)
    assert accel(65.0, 2.5) == pytest.approx(0.5)


def test_end_of_rated_life_is_a_fifth_less_capacitance_and_double_resistance():
    assert capacitance(1.0) == pytest.approx(120.0)
    assert esr(1.0) == pytest.approx(0.028)
    assert capacitance(0.25) == pytest.approx(135.0)  # half the fade in a quarter of the life


def test_the_trace_literals_agree_with_the_model():
    new = usable_at(0.0, REFERENCE.v_rated)
    assert abs(new - PACK_NEW_J) / PACK_NEW_J < 0.03
    eol = usable_at(1.0, REFERENCE.v_rated) / new
    assert abs(eol - PACK_AGED_FRACTION) < 0.05
    assert round(new) == 787 and round(eol, 2) == 0.74
    check = PACK_LIFE.twin_check
    assert check.years_to_trace_aged == pytest.approx(2.54, abs=0.01)
    f = fade_limit(REFERENCE.v_rated, PACK_NEW_J * PACK_AGED_FRACTION)
    assert usable_at(f, REFERENCE.v_rated) == pytest.approx(560.0, abs=0.01)


# --- The decision ----------------------------------------------------------


def test_least_voltage_for_a_new_pack():
    v = least_voltage(150.0, 0.014, ARM * 1.10)
    assert round(v, 2) == 2.13
    assert usable_joules(150.0, 0.014, v) >= ARM * 1.10
    assert usable_joules(150.0, 0.014, v - 0.001) < ARM * 1.10
    assert least_voltage(60.0, 0.060, ARM * 1.10) is None


def test_the_forty_degree_row():
    row = {p: pack_life(p, 40.0).years_of_write_back for p in ("fixed-2.7", "fixed-2.5", "fixed-2.3", JUST_ENOUGH)}
    assert row == {"fixed-2.7": 6.81, "fixed-2.5": 8.51, "fixed-2.3": 7.6, JUST_ENOUGH: 15.35}
    # The catalog spec's figures, to its own tolerance.
    for policy, spec in (("fixed-2.7", 6.8), ("fixed-2.5", 8.5), ("fixed-2.3", 7.6), (JUST_ENOUGH, 15.4)):
        assert row[policy] == pytest.approx(spec, abs=0.1)


def test_the_whole_table():
    got = {(r.pack_c, r.policy): r.years_of_write_back for r in PACK_LIFE.rows}
    assert got == {
        (35.0, "fixed-2.7"): 11.33, (35.0, "fixed-2.5"): 14.15, (35.0, "fixed-2.3"): 12.64, (35.0, JUST_ENOUGH): 25.51,
        (40.0, "fixed-2.7"): 6.81, (40.0, "fixed-2.5"): 8.51, (40.0, "fixed-2.3"): 7.60, (40.0, JUST_ENOUGH): 15.35,
        (45.0, "fixed-2.7"): 4.10, (45.0, "fixed-2.5"): 5.12, (45.0, "fixed-2.3"): 4.57, (45.0, JUST_ENOUGH): 9.23,
        (50.0, "fixed-2.7"): 2.47, (50.0, "fixed-2.5"): 3.08, (50.0, "fixed-2.3"): 2.75, (50.0, JUST_ENOUGH): 5.55,
    }  # fmt: skip
    assert not any(r.beyond_horizon for r in PACK_LIFE.rows)


def test_life_never_rises_with_pack_temperature():
    for policy in ("fixed-2.7", "fixed-2.5", "fixed-2.3", JUST_ENOUGH):
        years = [pack_life(policy, float(t)).years_of_write_back for t in range(30, 61, 5)]
        assert all(b <= a for a, b in zip(years, years[1:])), (policy, years)
        assert years[-1] < years[0]


def test_temperature_only_rescales_the_calendar():
    # The ageing rate factors into a temperature term and a voltage term,
    # and no policy looks at the temperature, so life at T1 over life at T2
    # is 2^((T2 - T1) / step) for every policy, up to one learn cycle.
    for policy in ("fixed-2.7", "fixed-2.5", JUST_ENOUGH):
        cool = pack_life(policy, 40.0).years_of_write_back
        warm = pack_life(policy, 50.0).years_of_write_back
        factor = 2.0 ** (10.0 / REFERENCE.temp_doubling_c)
        assert cool == pytest.approx(warm * factor, abs=factor * (STEP_Y + ROUND_Y) + ROUND_Y)


def test_lemma_2_a_fixed_voltage_has_one_best_value():
    volts = [round(2.0 + 0.01 * k, 2) for k in range(71)]
    lives = [fixed_life_years(v, 40.0) for v in volts]
    peak = lives.index(max(lives))
    assert all(b >= a for a, b in zip(lives[:peak], lives[1 : peak + 1]))
    assert all(b <= a for a, b in zip(lives[peak:], lives[peak + 1 :]))
    best = best_fixed_voltage(40.0)
    assert (best.charge_v_per_cell, best.years) == (2.44, 8.66)
    assert volts[peak] == 2.44
    # Under 2.06 V a cell a new pack does not cover the arm line at all.
    assert fixed_life_years(2.05, 40.0) == 0.0 and fixed_life_years(2.06, 40.0) > 0.0


def test_lemma_2_with_no_guard_just_enough_outlasts_every_fixed_voltage():
    # The part of the lemma that is a theorem (comparison of two scalar
    # ODEs; see spec_pack_ageing.md). One learn cycle of slack for the
    # calendar.
    enough = pack_life(JUST_ENOUGH, 40.0, 0.0).years_of_write_back
    assert enough == 21.36
    longest = 0.0
    for k in range(71):
        v = round(2.0 + 0.01 * k, 2)
        fixed = pack_life(f"fixed-{v}", 40.0).years_of_write_back
        assert enough + STEP_Y >= fixed
        longest = max(longest, fixed)
    assert longest == 8.67


def test_lemma_2_fails_once_the_guard_is_large():
    # The catalog spec states the lemma for the guarded policy. It does not
    # hold there: the guard makes just-enough charge higher than a fixed
    # voltage that is still (barely) over the arm line.
    best = best_fixed_voltage(40.0).years
    assert pack_life(JUST_ENOUGH, 40.0, 0.2).years_of_write_back == 10.96 > best
    assert pack_life(JUST_ENOUGH, 40.0, 0.3).years_of_write_back == 7.75 < best
    assert break_even_guard() == pytest.approx(0.269, abs=0.002)
    assert [g.beats_best_fixed for g in PACK_LIFE.guard_rows] == [True, True, True, False]


def test_just_enough_beats_the_best_fixed_voltage_at_every_tabulated_temperature():
    for t in pack.PACK_TEMPS_C:
        enough = pack_life(JUST_ENOUGH, t).years_of_write_back
        assert enough >= best_fixed_voltage(t).years
        # And by more against a fixed voltage held to the same guard.
        assert best_fixed_voltage(t, GUARD).years < best_fixed_voltage(t).years
    same = best_fixed_voltage(40.0, GUARD)
    assert (same.charge_v_per_cell, same.years) == (2.51, 6.54)


def test_the_walk_of_the_charge_voltage():
    by_year = {round(a.years): a for a in pack_trajectory(JUST_ENOUGH, 40.0)[:-1]}
    assert by_year[0].charge_v_per_cell == 2.13
    assert by_year[1].charge_v_per_cell == pytest.approx(2.18, abs=0.005)
    assert by_year[5].charge_v_per_cell == pytest.approx(2.28, abs=0.005)
    assert by_year[10].charge_v_per_cell == pytest.approx(2.43, abs=0.005)
    volts = [a.charge_v_per_cell for a in pack_trajectory(JUST_ENOUGH, 40.0)]
    assert all(b >= a for a, b in zip(volts, volts[1:]))
    last = pack_trajectory(JUST_ENOUGH, 40.0)[-1]
    assert last.write_back is False and last.years == 15.35
    assert last.usable_j == 422.3  # still over the 384 J line; the guard is what ran out


def _worst_between_cycles(days: int, guard: float, temp_c: float = 50.0) -> float:
    """Lowest usable energy at the end of any learn period, at the voltage
    chosen at its start."""
    walk = pack._walk(JUST_ENOUGH, temp_c, guard, REFERENCE, days, 30.0)
    return min(usable_joules(b["c_f"], b["esr_ohm"], a["v"]) for a, b in zip(walk, walk[1:]))


def test_write_back_is_never_armed_under_the_line_between_learn_cycles():
    # With the 10 % guard, a day of ageing at the chosen voltage leaves the
    # pack far over the arm line. With no guard it does not, even daily: the
    # guard is what pays for the time between measurements.
    assert _worst_between_cycles(pack.LEARN_DAYS, GUARD) == pytest.approx(420.5, abs=0.1)
    unguarded = _worst_between_cycles(pack.LEARN_DAYS, 0.0)
    assert unguarded == pytest.approx(382.5, abs=0.1)
    assert unguarded < ARM


def test_the_learn_period_is_dells_and_a_longer_one_eats_the_guard():
    # Dell's guide: every 24 hours for the supercapacitor pack.
    assert pack.LEARN_DAYS == 1 and PACK_LIFE.learn_days == 1
    assert "24 hours" in PACK_LIFE.policy_basis["learnDays"]
    assert "User's Guide" in PACK_LIFE.policy_basis["learnDays"]
    # What-ifs: a longer period reads a little longer (the pack sits at a
    # stale, lower voltage) and eats the guard; half-yearly dips under 384 J.
    lives = [pack_life(JUST_ENOUGH, 40.0, learn_days=d).years_of_write_back for d in (1, 7, 30, 91)]
    assert lives == [15.35, 15.36, 15.45, 15.71]
    assert _worst_between_cycles(7, GUARD) == pytest.approx(417.3, abs=0.1)
    assert _worst_between_cycles(91, GUARD) == pytest.approx(398.7, abs=0.1)
    half_yearly = _worst_between_cycles(182, GUARD)
    assert half_yearly == pytest.approx(375.9, abs=0.1)
    assert half_yearly < ARM


def test_forecast_from_two_years_of_learn_cycles():
    nameplate, fitted, actual = forecast_replacement(REFERENCE, 40.0, 2.0)
    assert nameplate == actual == pytest.approx(15.35, abs=0.005)
    assert fitted == pytest.approx(actual, abs=1e-6)
    # A pack that fades half again as fast: the model's own date is five
    # years late, the fit to what was measured is not.
    nameplate, fitted, actual = forecast_replacement(FAST_FADING, 40.0, 2.0)
    assert round(nameplate, 2) == 15.35
    assert round(actual, 2) == 10.23
    assert fitted == pytest.approx(actual, abs=0.05)
    assert actual == pytest.approx(nameplate / 1.5, abs=0.03)


# --- The second calibration ------------------------------------------------


def test_the_makers_chart_calibration_reproduces_the_points_read_from_it():
    assert CHART.temp_doubling_c == pytest.approx(7.22, abs=0.01)
    assert CHART.volt_doubling_v == pytest.approx(0.44, abs=0.005)
    to_eol = lambda t, v: CHART.tau_eol_h / accel(t, v, CHART) / 8760.0  # noqa: E731
    assert to_eol(40.0, 2.7) == pytest.approx(12.0)
    assert to_eol(85.0, 2.7) == pytest.approx(0.16)
    assert to_eol(40.0, 0.7 * 2.7) == pytest.approx(43.0)
    # Points not used in the fit, read by eye from the same chart: 50 C
    # about 4.2 years, 60 C about 1.55, 70 C about 0.6; 90% of rated about
    # 17.5 years and 80% about 27 at 40 C. The fit runs long against every
    # one of them: fit / reading - 1 is 4 to 14%, as the served basis says.
    over = []
    for t, years in ((50.0, 4.2), (60.0, 1.55), (70.0, 0.6)):
        over.append(to_eol(t, 2.7) / years - 1.0)
    for share, years in ((0.9, 17.5), (0.8, 27.0)):
        over.append(to_eol(40.0, share * 2.7) / years - 1.0)
    assert all(0.04 <= x <= 0.14 for x in over), over
    assert "the fit runs 4 to 14% longer than five more points" in CHART.basis["tauEolH"]


def test_the_two_calibrations_disagree_and_both_are_served():
    alt = {(r.pack_c, r.policy): r for r in PACK_LIFE.alternative.rows}
    assert alt[(40.0, "fixed-2.7")].years_of_write_back == 23.75
    assert alt[(40.0, JUST_ENOUGH)].years_of_write_back == 29.52
    assert alt[(50.0, "fixed-2.7")].years_of_write_back == 9.10
    assert alt[(50.0, JUST_ENOUGH)].years_of_write_back == 11.31
    # On the chart's weaker voltage sensitivity the gain is a quarter, not
    # more than double, and full charge is the best fixed voltage.
    ref = {(r.pack_c, r.policy): r.years_of_write_back for r in PACK_LIFE.rows}
    assert ref[(50.0, JUST_ENOUGH)] / ref[(50.0, "fixed-2.7")] > 2.2
    assert alt[(50.0, JUST_ENOUGH)].years_of_write_back / alt[(50.0, "fixed-2.7")].years_of_write_back < 1.3
    assert best_fixed_voltage(50.0, 0.0, CHART).charge_v_per_cell == 2.7
    assert alt[(35.0, JUST_ENOUGH)].beyond_horizon


# --- Against the second implementation -------------------------------------


def test_tool_uses_the_same_constants(tool):
    assert (tool.CELLS, tool.C0, tool.ESR0 * 1000, tool.V_RATED) == (
        REFERENCE.cells_in_series, REFERENCE.c0_f, REFERENCE.esr0_mohm, REFERENCE.v_rated)  # fmt: skip
    assert (tool.V_MIN_STACK, tool.ETA, tool.P_OUT) == (
        REFERENCE.v_min_stack, REFERENCE.efficiency, REFERENCE.save_watts)  # fmt: skip
    assert tool.ARM_J == ARM
    assert (tool.TAU_EOL_H, tool.T_REF, tool.DV_DOUBLE, tool.FADE_AT_EOL) == (
        REFERENCE.tau_eol_h, REFERENCE.ref_temp_c, REFERENCE.volt_doubling_v, REFERENCE.fade_at_eol)  # fmt: skip
    assert tool.DT_DOUBLE == pytest.approx(REFERENCE.temp_doubling_c)


def test_runge_kutta_agrees_with_the_closed_form(tool, tables):
    for v, joules in tables["usableNewJ"].items():
        assert usable_at(0.0, float(v)) == pytest.approx(joules, abs=0.01)
    assert usable_at(1.0, 2.7) == pytest.approx(tables["usableEolJ"], abs=0.01)
    # Aged, resistive and part-charged packs too, off the table.
    for c, r, v in ((120.0, 0.028, 2.7), (101.0, 0.051, 2.7), (90.0, 0.080, 2.4), (150.0, 0.15, 2.7)):
        assert usable_joules(c, r, v) == pytest.approx(tool.usable_j(c, r, v, dt=0.01), abs=0.02)


def test_least_voltages_agree(tables):
    for g, v in tables["leastVoltNew"].items():
        assert least_voltage(150.0, 0.014, ARM * (1 + float(g))) == pytest.approx(v, abs=1e-4)


def test_fixed_voltage_lives_agree(tables):
    for temp, row in tables["years"].items():
        for policy, years in row.items():
            if policy == JUST_ENOUGH:
                continue
            v = float(policy.split("-")[1])
            # The same quantity by two methods.
            assert fixed_life_years(v, float(temp)) == pytest.approx(years, abs=0.003)
            # The calendar rounds up to the next learn cycle, and the served
            # figure is rounded to two places.
            stepped = pack_life(policy, float(temp)).years_of_write_back
            assert -ROUND_Y <= stepped - years <= STEP_Y + ROUND_Y


def test_just_enough_lives_agree(tables):
    # A daily calendar against a continuous learn cycle. The calendar pack
    # spends each day at a voltage chosen at its start, so it ages a little
    # slower: within 0.015 year at every temperature and guard, less the
    # two-place rounding.
    for temp, row in tables["years"].items():
        stepped = pack_life(JUST_ENOUGH, float(temp)).years_of_write_back
        assert -ROUND_Y <= stepped - row[JUST_ENOUGH] <= 0.015
    for g, years in tables["guardYears40"].items():
        stepped = pack_life(JUST_ENOUGH, 40.0, float(g)).years_of_write_back
        assert -ROUND_Y <= stepped - years <= 0.015
    # A weekly calendar is further off, in the same direction.
    weekly = pack_life(JUST_ENOUGH, 40.0, learn_days=7).years_of_write_back
    assert 0.0 < weekly - tables["years"]["40"][JUST_ENOUGH] <= 0.05


def test_best_fixed_voltage_and_break_even_agree(tables):
    assert tables["bestFixed40"]["volts"] == pytest.approx(2.437, abs=0.002)
    assert best_fixed_voltage(40.0).years == pytest.approx(tables["bestFixed40"]["years"], abs=0.01)
    assert best_fixed_voltage(40.0, GUARD).years == pytest.approx(tables["bestFixedSameGuard40"]["years"], abs=0.01)
    assert break_even_guard() == pytest.approx(tables["breakEvenGuard"], abs=0.003)
    for got, want in zip(tables["walk40"], (2.18, 2.28, 2.43)):
        assert got == pytest.approx(want, abs=0.005)


# --- What is served --------------------------------------------------------


def test_every_constant_carries_a_basis_and_only_the_learn_period_is_dells():
    openings = ("Estimate", "Derived from two estimates", "The trace's own", "Read by eye", "KYOCERA AVX's datasheet")
    for cell in (REFERENCE, CHART):
        wire = cell.model_dump(by_alias=True)
        numeric = {k for k, v in wire.items() if isinstance(v, (int, float))}
        assert numeric == set(cell.basis), numeric ^ set(cell.basis)
        for key, text in cell.basis.items():
            assert len(text) > 20
            # Every cell constant says what it is; none is put down to Dell.
            assert text.startswith(openings), (key, text)
    wire = PACK_LIFE.model_dump(by_alias=True)
    assert set(PACK_LIFE.policy_basis) == {"learnDays", "guard", "horizonYears"} <= set(wire)
    assert PACK_LIFE.policy_basis["learnDays"].startswith("Dell PERC13 and PERC12 User's Guide")
    assert PACK_LIFE.policy_basis["guard"].startswith("Estimate")
    assert "no value for it was found" in PACK_LIFE.policy_basis["guard"]
    assert "no capacity, cell count, charge voltage or save" in PACK_LIFE.basis
    assert "learn-cycle period" not in PACK_LIFE.basis


def test_just_enough_is_served_as_a_what_if_not_as_dells_policy():
    # Dell's guide: after a learn cycle the pack "will charge back up to full
    # capacity". The page must not read as if the H975i varies its voltage.
    assert "charges it back up to full capacity" in PACK_LIFE.notes[0]
    assert "what-if" in PACK_LIFE.notes[0]
    for level in (1, 2, 3, 4, 5):
        intro = leveled(PACK_LIFE, level).intro
        assert "what-if" in intro, level
        assert "Dell's guide" in intro, level


def test_the_route_serves_the_table_at_every_level():
    from fastapi.testclient import TestClient

    client = TestClient(app)
    seen = set()
    for level in (1, 2, 3, 4, 5):
        body = client.get(f"/api/pack-life?level={level}").json()
        seen.add(body["intro"])
        assert [r["yearsOfWriteBack"] for r in body["rows"]] == [r.years_of_write_back for r in PACK_LIFE.rows]
        for figure in ("6.81 years", "15.35 years"):
            assert figure in body["intro"], (level, figure)
    assert len(seen) == 5
    assert leveled(PACK_LIFE, 3).intro == PACK_LIFE.intro


def test_the_write_trace_does_not_read_the_pack_model():
    from fastapi.testclient import TestClient

    body = TestClient(app).get("/api/write").json()
    assert body["energy"]["packNewJoules"] == 800.0
    assert body["energy"]["packAgedJoules"] == 560.0
