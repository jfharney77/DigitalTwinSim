"""DCI-055: keep or replace. The break-even s* = E / (u L), its
sensitivity to the embodied estimate, the second-life line, and the
refresh-interval curve, with the old traces pinned byte for byte."""

from __future__ import annotations

import ast
import hashlib
import json
import math
import pathlib

import pytest

from app.breakeven import (
    best_refresh,
    breakeven_saving,
    refresh_carbon,
    refresh_curve,
    refresh_schedule,
    use_carbon_per_year,
)
from app.constants import CONSTANTS, value as C
from app.engine import GRID_KEY, refurb_success, simulate
from app.models import Scenario
from app.presets import BLOCKS, CLEAN, COAL, DIY, ROLLOUT, SEALED, SERVICEABLE

EIGHT_YEARS = 2920


# --- The existing traces do not move ---------------------------------------

# sha256 of the trace and the log, taken before breakeven.py existed.
PINNED = {
    "default": (
        Scenario(config=BLOCKS, duration_d=120, events=ROLLOUT),
        "44823a7fc7e79170ac4976b2f810dae29f0aef214f343ce4f11afcdca5bfc24d",
    ),
    "diy": (
        Scenario(config=DIY, duration_d=120, events=ROLLOUT),
        "b71ea8e78b558a06ec1ef518c7b646fb414fbc9acbd333947e3a2725d3eadabe",
    ),
    "serviceable": (
        Scenario(config=SERVICEABLE, duration_d=EIGHT_YEARS),
        "a5c330fcda257ba3cf97e4a3e393726220f002700b2da1c918ca7424e0e71525",
    ),
    "sealed": (
        Scenario(config=SEALED, duration_d=EIGHT_YEARS),
        "88ab368f02f140fe0b3b7f86528464fc9b154d7c684c75e72d4df22f6562b571",
    ),
    "coal": (
        Scenario(config=COAL, duration_d=EIGHT_YEARS),
        "70c3df3343f1dd6b2cc44f62bd83083bc418865bbc89b4c90fd11fe0329ace53",
    ),
    "clean": (
        Scenario(config=CLEAN, duration_d=EIGHT_YEARS),
        "3d8065e26afc7b32315fafe1b61d39c0f48eaf297ae48ff35167f84cc63452a5",
    ),
}

OLD_SUMMARY_FIELDS = (
    "integration_hours", "mismatch_events", "availability_pct",
    "min_coverage_pct", "total_carbon_kg", "carbon_per_useful_year",
    "devices_consumed", "ewaste_kg", "tco_usd", "got_second_life",
)


def digest(scenario: Scenario) -> str:
    trace, log, _ = simulate(scenario)
    blob = json.dumps(
        [
            [s.model_dump(by_alias=True) for s in trace],
            [e.model_dump(by_alias=True) for e in log],
        ],
        sort_keys=True, separators=(",", ":"),
    ).encode()
    return hashlib.sha256(blob).hexdigest()


@pytest.mark.parametrize("name", sorted(PINNED))
def test_existing_traces_are_byte_identical(name):
    scenario, expected = PINNED[name]
    assert digest(scenario) == expected


def test_the_old_summary_numbers_are_unchanged():
    _, _, s = simulate(Scenario(config=SERVICEABLE, duration_d=EIGHT_YEARS))
    assert {f: getattr(s, f) for f in OLD_SUMMARY_FIELDS} == {
        "integration_hours": 0.0, "mismatch_events": 0,
        "availability_pct": 100.0, "min_coverage_pct": 100.0,
        "total_carbon_kg": 440.5, "carbon_per_useful_year": 55.1,
        "devices_consumed": 1, "ewaste_kg": 0.0, "tco_usd": 2160.0,
        "got_second_life": True,
    }


def test_telecom_summary_carries_no_replacement():
    _, _, s = simulate(Scenario(config=BLOCKS, duration_d=120, events=ROLLOUT))
    assert s.breakeven_saving is None
    assert s.refresh_curve == []
    assert s.replacement is None


def test_breakeven_module_is_pure():
    src = pathlib.Path(__file__).parent.parent / "app" / "breakeven.py"
    tree = ast.parse(src.read_text())
    imported = [
        n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
    ]
    assert [getattr(n, "module", None) for n in imported] == ["__future__"]


# --- The spec's table, from the twin's constants ---------------------------

# (grid, kWh/yr, u, s* at L=4, s* at L=5), E = 280 (virgin chassis).
TABLE = [
    ("clean", 60, 3.0, 23.33, 18.67),
    ("clean", 200, 10.0, 7.00, 5.60),
    ("average", 60, 21.0, 3.33, 2.67),
    ("average", 200, 70.0, 1.00, 0.80),
    ("coal", 60, 51.0, 1.37, 1.10),
    ("coal", 200, 170.0, 0.41, 0.33),
]


@pytest.mark.parametrize("grid,kwh,u,s4,s5", TABLE)
def test_the_six_table_rows(grid, kwh, u, s4, s5):
    e = C("embodied_kg")
    assert e == 280
    got_u = use_carbon_per_year(kwh, C(GRID_KEY[grid]))
    assert got_u == pytest.approx(u, abs=1e-9)
    assert round(breakeven_saving(e, got_u, 4), 2) == s4
    assert round(breakeven_saving(e, got_u, 5), 2) == s5


@pytest.mark.parametrize("grid,kwh,u,s4,s5", TABLE)
def test_the_summary_reports_the_table_rows(grid, kwh, u, s4, s5):
    """The same six rows through the engine, virgin chassis so E is 280."""
    for life, want in ((4, s4), (5, s5)):
        cfg = SERVICEABLE.model_copy(update={
            "grid": grid, "annual_kwh": kwh, "first_owner_years": life,
            "chassis_recycled": False,
        })
        _, _, s = simulate(Scenario(config=cfg, duration_d=EIGHT_YEARS))
        r = s.replacement
        assert r.embodied_kg == 280.0
        assert r.use_kg_per_year == pytest.approx(u)
        assert r.payback_years == life
        assert round(s.breakeven_saving, 2) == want
        assert s.breakeven_saving == r.breakeven_saving
        # The true s* decides, not the rounded one: average at 200 kWh over
        # 4 years is exactly 1.00, which is "cannot pay back".
        assert r.can_pay_back == (280 / (u * life) < 1.0)


def test_hand_calculation_coal_200():
    # 200 kWh x 0.85 = 170 kg a year; 4 years = 680 kg; 280 / 680 = 0.4118.
    assert breakeven_saving(280, 170, 4) == pytest.approx(0.41176, abs=1e-5)


def test_recycled_chassis_lowers_every_breakeven_by_its_saving():
    k = 1.0 - C("recycled_chassis_saving")
    for grid in GRID_KEY:
        for kwh in (20, 60, 200):
            base = SERVICEABLE.model_copy(update={"grid": grid, "annual_kwh": kwh})
            virgin = base.model_copy(update={"chassis_recycled": False})
            a = simulate(Scenario(config=base, duration_d=EIGHT_YEARS))[2]
            b = simulate(Scenario(config=virgin, duration_d=EIGHT_YEARS))[2]
            assert a.breakeven_saving == pytest.approx(
                b.breakeven_saving * k, rel=1e-3,
            )


def test_breakeven_scales_as_one_over_u_and_one_over_l():
    base = breakeven_saving(280, 21, 4)
    assert breakeven_saving(280, 42, 4) == pytest.approx(base / 2)
    assert breakeven_saving(280, 21, 8) == pytest.approx(base / 2)
    assert breakeven_saving(560, 21, 4) == pytest.approx(base * 2)


def test_limiting_cases():
    # Break-even exactly where the saving equals the manufacture.
    e, u, life = 280.0, 170.0, 4
    s = breakeven_saving(e, u, life)
    assert s * u * life == pytest.approx(e)
    # Full displacement leaves nothing to repay.
    assert breakeven_saving(e, u, life, displaced_kg=e) == 0.0
    with pytest.raises(ValueError):
        breakeven_saving(e, 0.0, life)
    with pytest.raises(ValueError):
        breakeven_saving(e, u, life, displaced_kg=e + 1)


# --- Default says never, coal at 200 kWh gives a percentage ----------------

def test_default_config_cannot_pay_back():
    _, _, s = simulate(Scenario(config=SERVICEABLE, duration_d=EIGHT_YEARS))
    r = s.replacement
    # 246.4 / (60 x 0.35 x 4) = 2.933
    assert r.breakeven_saving == pytest.approx(2.9333, abs=1e-4)
    assert not r.can_pay_back
    # u L = 21 x 4 = 84 kg: even a laptop drawing nothing saves only this.
    assert r.max_saving_kg == 84.0
    assert r.max_saving_kg < r.embodied_kg
    assert not r.verdict_rests_on_estimate


def test_coal_at_200_kwh_gives_a_percentage():
    cfg = SERVICEABLE.model_copy(update={"grid": "coal", "annual_kwh": 200})
    _, _, s = simulate(Scenario(config=cfg, duration_d=EIGHT_YEARS))
    r = s.replacement
    # 246.4 / 680 = 0.3624 with the recycled chassis.
    assert r.breakeven_saving == pytest.approx(0.3624, abs=1e-4)
    assert r.can_pay_back
    assert not r.verdict_rests_on_estimate


# --- Sensitivity to the embodied estimate ----------------------------------

def test_range_ends_come_from_the_constants_table():
    assert C("embodied_low_kg") == 209 and C("embodied_high_kg") == 364
    assert C("embodied_low_kg") < C("embodied_kg") < C("embodied_high_kg")


def test_which_table_rows_rest_on_the_embodied_estimate():
    """Across 209 to 364 kg, nine of the twelve table cells keep their
    verdict. Three do not, and the summary flags exactly those. DCI-055
    named only the first (average grid, 200 kWh, 4 years: 0.75 to 1.30);
    working the table through finds two more at L = 5."""
    flips = {}
    for grid, kwh, u, _, _ in TABLE:
        for life in (4, 5):
            cfg = SERVICEABLE.model_copy(update={
                "grid": grid, "annual_kwh": kwh, "first_owner_years": life,
                "chassis_recycled": False,
            })
            r = simulate(Scenario(config=cfg, duration_d=EIGHT_YEARS))[2].replacement
            assert r.breakeven_saving_low == pytest.approx(209 / (u * life), abs=1e-4)
            assert r.breakeven_saving_high == pytest.approx(364 / (u * life), abs=1e-4)
            assert r.breakeven_saving_low < r.breakeven_saving < r.breakeven_saving_high
            assert r.verdict_rests_on_estimate == (
                (209 / (u * life) < 1) != (364 / (u * life) < 1)
            )
            if r.verdict_rests_on_estimate:
                flips[(grid, kwh, life)] = (
                    round(r.breakeven_saving_low, 2),
                    round(r.breakeven_saving_high, 2),
                )
    assert flips == {
        ("average", 200, 4): (0.75, 1.30),   # 209/280 and 364/280
        ("average", 200, 5): (0.60, 1.04),   # 209/350 and 364/350
        ("coal", 60, 5): (0.82, 1.43),       # 209/255 and 364/255
    }


# --- The second-life line --------------------------------------------------

def test_second_life_line_uses_the_designs_own_refurb_odds():
    for cfg in (SERVICEABLE, SEALED):
        r = simulate(Scenario(config=cfg, duration_d=EIGHT_YEARS))[2].replacement
        odds = refurb_success(cfg)
        assert r.second_life_odds == pytest.approx(odds, abs=0.005)
        assert r.displaced_kg == pytest.approx(odds * r.embodied_kg, abs=0.06)
        assert r.breakeven_saving_displaced == pytest.approx(
            r.breakeven_saving * (1 - odds), abs=1e-3,
        )
        assert r.breakeven_saving_displaced < r.breakeven_saving


# --- The refresh curve ------------------------------------------------------

@pytest.mark.parametrize("horizon", range(1, 9))
def test_every_year_of_the_horizon_is_covered_exactly_once(horizon):
    for interval in range(1, horizon + 1):
        covered: list[int] = []
        for bought, years in refresh_schedule(interval, horizon):
            assert years >= 1
            covered.extend(range(bought, bought + years))
        assert covered == list(range(horizon))
        assert len(refresh_schedule(interval, horizon)) == math.ceil(horizon / interval)


def test_curve_sum_identity_with_no_progress():
    """With gamma 0 the use term is u0 x H whatever the interval, so the
    curve is the purchase count times E on top of one constant."""
    e, u, h = 246.4, 21.0, 8
    for t, kg, n in refresh_curve(e, u, 0.0, h):
        assert n == math.ceil(h / t)
        assert kg == pytest.approx(n * e + u * h)


def test_never_refresh_wins_when_devices_do_not_improve():
    for u in (3.0, 21.0, 170.0):
        for h in range(1, 9):
            best, curve = best_refresh(280.0, u, 0.0, h)
            assert best == h
            assert [t for t, _, _ in curve] == list(range(1, h + 1))


def test_refresh_carbon_hand_calculation():
    # E 100, u0 50, gamma 0.1, replace every 2 years over 4:
    # (100 + 50 x 2) + (100 + 50 x 0.81 x 2) = 200 + 181 = 381.
    assert refresh_carbon(100, 50, 0.1, 2, 4) == pytest.approx(381.0)
    # Cut at the horizon: every 3 years over 4 is 3 years then 1.
    # (100 + 150) + (100 + 50 x 0.729 x 1) = 386.45.
    assert refresh_carbon(100, 50, 0.1, 3, 4) == pytest.approx(386.45)


def test_fast_enough_progress_makes_refreshing_win():
    """The curve is not rigged to say never: at 30% a year on a heavy
    coal-grid machine, replacing inside the horizon costs less."""
    best, curve = best_refresh(246.4, 170.0, 0.30, 8)
    assert best < 8
    kg = {t: c for t, c, _ in curve}
    assert kg[best] < kg[8]


def test_summary_curve_matches_the_closed_form_and_marks_its_minimum():
    gamma = C("device_efficiency_gain_per_year")
    for cfg in (SERVICEABLE, COAL, CLEAN, SEALED):
        _, _, s = simulate(Scenario(config=cfg, duration_d=EIGHT_YEARS))
        r = s.replacement
        assert r.horizon_years == 8
        assert [p.years for p in s.refresh_curve] == list(range(1, 9))
        for p in s.refresh_curve:
            assert p.kg == pytest.approx(
                refresh_carbon(r.embodied_kg, r.use_kg_per_year, gamma, p.years, 8),
                abs=0.06,
            )
            assert p.devices == math.ceil(8 / p.years)
        low = min(p.kg for p in s.refresh_curve)
        assert r.best_refresh_kg == low
        assert {p.years: p.kg for p in s.refresh_curve}[r.best_refresh_years] == low
        assert r.efficiency_gain_per_year == gamma
        assert r.efficiency_gain_estimated


def test_where_no_replacement_pays_back_never_refreshing_is_best():
    """s* >= 1 means a perfect device cannot repay E in L years, and the
    curve agrees at the twin's rate of progress: keep it all 8 years."""
    for grid in GRID_KEY:
        for kwh in (20, 60, 120, 200):
            cfg = SERVICEABLE.model_copy(update={"grid": grid, "annual_kwh": kwh})
            r = simulate(Scenario(config=cfg, duration_d=EIGHT_YEARS))[2].replacement
            if not r.can_pay_back:
                assert r.best_refresh_years == r.horizon_years, (grid, kwh)


def test_short_runs_still_get_a_one_year_horizon():
    _, _, s = simulate(Scenario(config=SERVICEABLE, duration_d=30))
    assert s.replacement.horizon_years == 1
    assert [p.years for p in s.refresh_curve] == [1]


def test_the_gain_constant_is_a_flagged_estimate_with_its_reading():
    c = CONSTANTS["device_efficiency_gain_per_year"]
    assert c.estimated and "estimate" in c.source
    assert "25.06 kWh" in c.source and "19 kWh" in c.source
    # The arithmetic the source line states: (19 / 25.06)^(1/6) = 0.955.
    assert 1 - (19 / 25.06) ** (1 / 6) == pytest.approx(c.value, abs=0.001)
    assert 1 - (19 / 25.06) ** (1 / 4.2) == pytest.approx(0.064, abs=0.001)
