"""DCI-333: a desktop supply on three timescales (``twinkit/psu.py``).

The figures are pinned here and recomputed by ``tools/psu_tables.py``, which
imports nothing from twinkit: Simpson's rule in a different variable, a
per-spike Monte Carlo, a fixed-step filter, a stepped capacitor and a stepped
run of Intel's test cycle. ``DellAlienwareArea51/spec_psu.md`` has the
derivation and the table of where the catalog item's figures moved.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from twinkit import psu

REPO = Path(__file__).resolve().parents[2]

# The catalog item's worked build: a 500 W Platinum supply and a 180 W card,
# 320 W while gaming and 422 W with processor and card at their limits.
WORKING = psu.SpikeStats(20.0, 1.4, 0.15, 0.0005, 1.0, "estimate")
PESSIMISTIC = psu.SpikeStats(20.0, 1.8, 0.25, 0.0005, 1.0, "estimate")
SUPPLY = psu.SupplySpec(500.0, "platinum", 1.25, 0.005, 390.0, 390.0, 300.0, 0.95)
TGP, GAMING, LIMITS = 180.0, 320.0, 422.0


def at(k: float = 1.25, ms: float = 5.0) -> psu.SupplySpec:
    return replace(SUPPLY, opp_ratio=k, opp_tau_s=ms / 1000.0)


@pytest.fixture(scope="module")
def tool():
    path = REPO / "tools" / "psu_tables.py"
    spec = importlib.util.spec_from_file_location("psu_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_tool_shares_no_code_with_twinkit():
    source = (REPO / "tools" / "psu_tables.py").read_text()
    code = source.split('"""', 2)[2]
    assert "import twinkit" not in code and "from twinkit" not in code
    assert "from app" not in code and "import app" not in code


# --- the catalog item's table (all estimates) -------------------------------

SPEC_TABLE = [
    # (base W, k, filter ms, spikes, the catalog's figure, this module's)
    (GAMING, 1.25, 5.0, WORKING, 1.8e-4, 1.793e-4),
    (GAMING, 1.40, 5.0, WORKING, 1.0e-6, 1.045e-6),
    (GAMING, 1.50, 5.0, WORKING, 3.3e-8, 3.31e-8),
    (LIMITS, 1.25, 5.0, WORKING, 0.15, 0.1522),
    (LIMITS, 1.40, 5.0, WORKING, 1.1e-3, 1.113e-3),
    (LIMITS, 1.50, 5.0, WORKING, 3.7e-5, 3.735e-5),
    (LIMITS, 1.25, 1.0, WORKING, 9.6, 9.617),
    (LIMITS, 1.25, 2.0, WORKING, 2.1, 2.085),
    (LIMITS, 1.25, 10.0, WORKING, 0.013, 0.01317),
    (LIMITS, 1.25, 20.0, WORKING, 7.5e-4, 7.544e-4),
    (GAMING, 1.25, 5.0, PESSIMISTIC, 9.0, 9.401),
]


@pytest.mark.parametrize("base,k,ms,spikes,catalog,pinned", SPEC_TABLE)
def test_the_catalog_table_is_reproduced(base, k, ms, spikes, catalog, pinned, tool):
    rate = psu.trip_rate_per_hour(at(k, ms), spikes, base, TGP)
    assert rate == pytest.approx(pinned, rel=2e-3)
    # The catalog quotes two figures; "about 9" is quoted to one.
    assert rate == pytest.approx(catalog, rel=0.06)
    independent = tool.trips_per_hour(
        dict(rate_hz=spikes.rate_hz, a_median=spikes.a_median, a_sigma=spikes.a_sigma,
             tau_median_s=spikes.tau_median_s, tau_sigma=spikes.tau_sigma),
        SUPPLY.rated_w, k, ms / 1000.0, base, TGP)
    assert rate == pytest.approx(independent, rel=1e-3)


def test_the_minimum_trip_point_for_one_in_ten_thousand_hours(tool):
    k = psu.min_opp_ratio(at(), WORKING, LIMITS, TGP, 1e-4)
    assert k == pytest.approx(1.4712, abs=5e-4)          # the catalog says about 1.47
    assert psu.trip_rate_per_hour(at(k), WORKING, LIMITS, TGP) == pytest.approx(1e-4, rel=1e-6)
    scanned = tool.min_opp_ratio_scan(tool.WORKING, 500.0, 0.005, LIMITS, TGP, 1e-4)
    assert abs(scanned - k) <= 0.001
    assert math.isinf(psu.min_opp_ratio(at(), PESSIMISTIC, 499.0, 2000.0, 1e-12, ceiling=1.2))


def test_the_rtx_5080_row_needs_a_base_load_the_catalog_did_not_state():
    """2.6e-2 trips/h on a hypothetical 850 W supply: reproduced with the
    422 W build's card swapped for a 360 W one (422 - 180 + 360 = 602 W)."""
    big = psu.SupplySpec(850.0, "gold", 1.25, 0.005, 390.0, 390.0, 300.0, 0.95)
    assert psu.trip_rate_per_hour(big, WORKING, 602.0, 360.0) == pytest.approx(0.026, rel=0.03)


def test_the_scratch_check_in_the_catalog(tool):
    """0.00955 per spike closed form against 0.00935 by Monte Carlo."""
    p = psu.trip_probability(at(1.10), PESSIMISTIC, LIMITS, TGP)
    assert p == pytest.approx(0.00955, abs=5e-5)
    mc, se = tool.monte_carlo_per_spike(tool.PESSIMISTIC, 500.0, 1.10, 0.005, LIMITS, TGP, 200_000, 333)
    assert abs(mc - p) < 3 * se


# --- properties --------------------------------------------------------------

def test_no_spikes_means_no_trips():
    none = replace(WORKING, rate_hz=0.0)
    assert psu.trip_rate_per_hour(at(), none, LIMITS, TGP) == 0.0
    run = psu.simulate(at(), none, LIMITS, TGP, 3600.0, 1)
    assert (run.spikes, run.trips, run.max_filtered_w) == (0, 0, LIMITS)


def test_the_rate_moves_the_right_way_with_every_input():
    base = psu.trip_rate_per_hour(at(), WORKING, LIMITS, TGP)
    assert psu.trip_rate_per_hour(at(), replace(WORKING, rate_hz=40.0), LIMITS, TGP) == pytest.approx(2 * base)
    assert psu.trip_rate_per_hour(at(), replace(WORKING, a_median=1.5), LIMITS, TGP) > base
    assert psu.trip_rate_per_hour(at(), WORKING, LIMITS + 20.0, TGP) > base
    assert psu.trip_rate_per_hour(at(1.3), WORKING, LIMITS, TGP) < base
    rates = [psu.trip_rate_per_hour(at(1.25, ms), WORKING, LIMITS, TGP) for ms in (1, 2, 5, 10, 20)]
    assert rates == sorted(rates, reverse=True)
    # A base load at or over the trip point trips on everything.
    assert psu.trip_probability(at(1.0), WORKING, 500.0, TGP) == 1.0


def test_the_threshold_falls_with_length_and_ends_at_the_headroom():
    taus = [10 ** (e / 4) * 1e-5 for e in range(0, 22)]
    need = [psu.spike_threshold(at(), LIMITS, TGP, t) for t in taus]
    assert need == sorted(need, reverse=True)
    floor = 1.0 + (1.25 * 500.0 - LIMITS) / TGP
    assert psu.spike_threshold(at(), LIMITS, TGP, 10.0) == pytest.approx(floor)
    assert all(n >= floor for n in need)
    assert math.isinf(psu.spike_threshold(at(), LIMITS, TGP, 0.0))
    # The envelope is the same statement in multiples of the rating: it ends
    # at the trip point and does not depend on the card.
    env = psu.tolerance_envelope(at(), LIMITS, TGP, [1e-4, 1e-3, 1e-2, 10.0])
    assert env == sorted(env, reverse=True) and env[-1] == pytest.approx(1.25)
    assert psu.tolerance_envelope(at(), LIMITS, 999.0, [1e-3])[0] == pytest.approx(env[1])


SIM_CASES = [
    # (k, filter ms, base W, spikes) at one spike every five seconds, so
    # spikes do not meet and the closed form should be the whole story.
    (1.10, 5.0, LIMITS, PESSIMISTIC),
    (1.10, 1.0, LIMITS, PESSIMISTIC),
    (1.25, 5.0, 380.0, PESSIMISTIC),
    (1.10, 2.0, LIMITS, WORKING),
    (1.15, 10.0, LIMITS, PESSIMISTIC),
]


@pytest.mark.parametrize("seed,case", list(enumerate(SIM_CASES, start=1)))
def test_closed_form_and_simulation_agree_when_spikes_do_not_meet(seed, case):
    k, ms, base, spikes = case
    sparse = replace(spikes, rate_hz=0.2)
    seconds = 300_000.0
    run = psu.simulate(at(k, ms), sparse, base, TGP, seconds, seed)
    expected = psu.trip_probability(at(k, ms), sparse, base, TGP) * sparse.rate_hz * seconds
    assert expected > 25, "the case must trip often enough to test"
    assert abs(run.trips - expected) < 3 * math.sqrt(expected)
    assert run.trips_with_company <= max(2, 0.05 * run.trips)
    assert run == psu.simulate(at(k, ms), sparse, base, TGP, seconds, seed)   # seeded


def test_overlapping_spikes_trip_more_than_the_closed_form_says():
    """The finding the catalog item's validity test (rate x mean length much
    less than 1; here 0.016) does not catch. With a 1 ms filter at 422 W the
    simulation trips about 1.7 times as often as the closed form, and the
    trips that one spike could have caused alone are the closed form's."""
    supply = at(1.25, 1.0)
    hours = 25.0
    run = psu.simulate(supply, WORKING, LIMITS, TGP, hours * 3600.0, 333)
    closed = psu.trip_rate_per_hour(supply, WORKING, LIMITS, TGP) * hours
    alone = run.trips - run.trips_with_company
    assert abs(alone - closed) < 3 * math.sqrt(closed)
    assert 1.4 < run.trips / closed < 2.0
    assert run.trips_with_company > 0.3 * run.trips
    assert run.max_filtered_w > supply.opp_ratio * supply.rated_w


# --- the filter --------------------------------------------------------------

def _stepped_gain(tau: float, opp_tau: float, stages: int) -> float:
    ts = opp_tau / stages
    dt = min(tau, ts) / 2000.0
    y1 = y2 = top = 0.0
    t = 0.0
    while t < tau + 12 * opp_tau:
        u = 1.0 if t < tau else 0.0
        y1 += (u - y1) * dt / ts
        y2 += (y1 - y2) * dt / ts
        top = max(top, y1 if stages == 1 else y2)
        t += dt
    return top


@pytest.mark.parametrize("stages", [1, 2])
@pytest.mark.parametrize("tau_ms", [0.3, 2.0, 5.0, 30.0])
def test_filter_gain_against_a_stepped_filter(stages, tau_ms):
    exact = psu.filter_gain(tau_ms / 1000.0, 0.005, stages)
    assert exact == pytest.approx(_stepped_gain(tau_ms / 1000.0, 0.005, stages), rel=2e-3)
    assert 0.0 < exact < 1.0


def test_two_stages_with_the_same_total_time_constant_move_the_rate():
    """The risk the catalog item names: real protection is not one
    first-order filter. Two equal stages of 2.5 ms pass short spikes less
    and long ones more; at 422 W the rate goes from 0.152 to 0.249 an hour."""
    one = psu.trip_rate_per_hour(at(), WORKING, LIMITS, TGP)
    two = psu.trip_rate_per_hour(at(), WORKING, LIMITS, TGP, stages=2)
    assert (one, two) == (pytest.approx(0.1522, rel=2e-3), pytest.approx(0.2489, rel=2e-3))
    assert psu.filter_gain(0.0005, 0.005, 2) < psu.filter_gain(0.0005, 0.005, 1)
    assert psu.filter_gain(0.01, 0.005, 2) > psu.filter_gain(0.01, 0.005, 1)
    sparse = replace(PESSIMISTIC, rate_hz=0.2)
    run = psu.simulate(at(1.10), sparse, LIMITS, TGP, 150_000.0, 7, stages=2)
    expected = psu.trip_probability(at(1.10), sparse, LIMITS, TGP, stages=2) * 0.2 * 150_000.0
    assert abs(run.trips - expected) < 3 * math.sqrt(expected)
    with pytest.raises(ValueError):
        psu.filter_gain(0.001, 0.005, 3)


# --- what Intel and PCI-SIG publish ------------------------------------------

def test_the_test_cycle_reproduces_intels_example_for_a_1000_w_supply():
    """Table 3-4 of the ATX12VO guide: the lower level that makes each
    cycle's RMS the rating. Intel prints 817, 663, 693 and 749 W; the last
    computes to 748.3."""
    printed = {0.10: 817, 0.20: 663, 0.25: 693, 0.50: 749}
    for row in psu.EXCURSION_TABLE:
        watts = psu.excursion_rest_fraction(row) * 1000.0
        assert abs(watts - printed[row.duty]) <= 1.0
        rms = math.sqrt(row.duty * (row.percent / 100.0) ** 2 + (1 - row.duty) * (watts / 1000.0) ** 2)
        assert rms == pytest.approx(1.0)


def test_the_settled_test_peak_against_a_stepped_run(tool):
    for ms in (1.0, 5.0, 20.0):
        for row in psu.EXCURSION_TABLE:
            exact = psu.excursion_test_peak(at(1.25, ms), row)
            stepped = tool.stepped_test_peak(row.percent, row.seconds, row.duty, ms / 1000.0)
            assert exact == pytest.approx(stepped, rel=2e-3)
            assert psu.excursion_rest_fraction(row) < exact <= row.percent / 100.0


def test_the_catalogs_working_point_would_fail_intels_test():
    """125 % with a 5 ms filter shuts down in the 160 % for 10 ms row. A
    supply that passes needs 148 % with that filter, or a slower one."""
    margins = psu.excursion_test_margins(at(1.25, 5.0))
    assert [m > 0 for m in margins] == [True, False, True, True]
    assert margins[1] == pytest.approx(-0.2275, abs=1e-3)
    floors = {ms: psu.min_opp_ratio_for_excursions(at(1.25, ms)) for ms in (1, 2, 5, 10, 20)}
    assert floors == {
        1: pytest.approx(1.600, abs=1e-3), 2: pytest.approx(1.594, abs=1e-3),
        5: pytest.approx(1.477, abs=1e-3), 10: pytest.approx(1.277, abs=1e-3),
        20: pytest.approx(1.197, abs=1e-3),
    }
    assert all(m >= -1e-12 for m in psu.excursion_test_margins(at(floors[5], 5.0)))


def test_the_card_limit_is_pci_sigs():
    assert psu.cem_excursion_limit(50e-6) == 3.0 == psu.cem_excursion_limit(100e-6)
    assert psu.cem_excursion_limit(1e-3) == pytest.approx(2.5, abs=1e-3)
    assert psu.cem_excursion_limit(1e-2) == pytest.approx(2.0, abs=1e-3)
    assert psu.cem_excursion_limit(1e-1) == pytest.approx(1.5, abs=1e-3)
    assert psu.cem_excursion_limit(1.0) == 1.0 == psu.cem_excursion_limit(5.0)


def test_clipping_spikes_at_the_card_limit(tool):
    for k, ms, base in ((1.10, 5.0, LIMITS), (1.25, 1.0, LIMITS), (1.10, 1.0, LIMITS)):
        free = psu.trip_rate_per_hour(at(k, ms), PESSIMISTIC, base, TGP)
        clipped = psu.trip_rate_per_hour(at(k, ms), PESSIMISTIC, base, TGP, within_cem=True)
        assert 0.0 < clipped <= free
        independent = tool.trips_per_hour(tool.PESSIMISTIC, 500.0, k, ms / 1000.0, base, TGP, clip=True)
        assert clipped == pytest.approx(independent, rel=0.02)
    # Enough headroom and no allowed spike can trip: 3 x 180 W is the most
    # the card may draw, and 250 + 360 W is under 1.25 x 500 W.
    assert psu.trip_rate_per_hour(at(), PESSIMISTIC, 250.0, TGP, within_cem=True) == 0.0
    assert psu.trip_rate_per_hour(at(), PESSIMISTIC, 250.0, TGP) > 0.0
    dots = psu.sample_spikes(at(1.10), PESSIMISTIC, LIMITS, TGP, 4000, 1, within_cem=True)
    assert all(d.a <= psu.cem_excursion_limit(d.tau_s) + 1e-12 for d in dots)
    assert dots == psu.sample_spikes(at(1.10), PESSIMISTIC, LIMITS, TGP, 4000, 1, within_cem=True)
    assert any(d.trips for d in dots) and not all(d.trips for d in dots)


# --- hold-up -----------------------------------------------------------------

def test_hold_up(tool):
    assert psu.bulk_joules(SUPPLY) == pytest.approx(12.1, abs=0.05)
    got = [psu.hold_up_ms(SUPPLY, w) for w in (320.0, 422.0, 500.0)]
    assert got == [pytest.approx(36.0, abs=0.5), pytest.approx(27.3, abs=0.5), pytest.approx(23.0, abs=0.5)]
    assert psu.hold_up_ms(SUPPLY, 422.0) == pytest.approx(tool.hold_up_ms_stepped(422.0, dt=1e-6), rel=1e-3)
    assert math.isinf(psu.hold_up_ms(SUPPLY, 0.0))
    # A typical spike draws under 0.1 J against 12 J in the capacitor.
    assert psu.spike_joules(TGP, 1.4, 0.0005) == pytest.approx(0.036)


def test_a_capacitor_sized_from_the_requirement_meets_it_exactly():
    for rated in (500.0, 850.0, 1500.0):
        uf = psu.bulk_uf_for_hold_up(rated, psu.HOLD_UP_REQUIRED_MS, 390.0, 300.0, 0.95)
        sized = replace(SUPPLY, rated_w=rated, bulk_uf=uf)
        assert psu.hold_up_ms(sized, rated) == pytest.approx(17.0)
    # The catalog's 390 uF holds 500 W for 23 ms, over Intel's 17.
    assert psu.hold_up_ms(SUPPLY, 500.0) > psu.HOLD_UP_REQUIRED_MS


# --- efficiency --------------------------------------------------------------

def test_efficiency_runs_through_the_80_plus_points(tool):
    for tier, points in psu.EIGHTY_PLUS_115V.items():
        for load, percent in points:
            assert psu.efficiency_percent(tier, load) == percent
        assert psu.efficiency_percent(tier, 0.01) == points[0][1]
        assert psu.efficiency_percent(tier, 1.3) == points[-1][1]
    assert psu.efficiency_percent("platinum", 0.35) == pytest.approx(91.0)
    for tier in ("gold", "platinum"):
        for x in (0.1, 0.33, 0.64, 0.844, 1.0):
            assert psu.efficiency_percent(tier, x) == pytest.approx(tool.efficiency(tier, x))


def test_wall_watts_and_heat():
    for dc, heat in ((GAMING, 31.0), (LIMITS, 47.2)):
        wall, lost = psu.wall_and_heat(SUPPLY, dc)
        assert wall - dc == lost
        assert lost == pytest.approx(heat, abs=0.1)


def test_margin_map_is_rows_of_filters_and_columns_of_trip_points():
    grid = psu.margin_map(SUPPLY, WORKING, LIMITS, TGP, [1.25, 1.4], [0.001, 0.005, 0.02])
    assert [len(row) for row in grid] == [2, 2, 2]
    assert grid[1][0] == pytest.approx(0.1522, rel=2e-3)
    assert grid[0][0] > grid[1][0] > grid[2][0] and grid[1][0] > grid[1][1]
