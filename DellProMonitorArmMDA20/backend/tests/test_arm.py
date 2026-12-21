"""The arm's mechanics (app/arm.py): the values the catalog item pins, and
the rules that keep Dell's figures, the quoted ones and the estimates apart."""

from __future__ import annotations

import dataclasses
import math

import pytest

from app import arm
from app.arm import SPEC, Figure
from twinkit.mount import RECORDS
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(arm, also_ban=("random",))


# --- the pinned values --------------------------------------------------------

def test_the_weight_range_is_a_4_55_to_1_travel_of_the_anchor():
    assert arm.range_ratio() == pytest.approx(4.545, abs=5e-4)
    assert f"{arm.range_ratio():.2f}" == "4.55"
    assert arm.anchor_offset(0.0) == pytest.approx(1.0)
    assert arm.anchor_offset(1.0) == pytest.approx(arm.range_ratio())


def test_the_hold_band_at_level_is_0_408_kg():
    """tau_f / (g L) with tau_f = 1 N·m and L = 0.25 m, both estimates."""
    assert SPEC.joint_friction_nm.value == 1.0 and SPEC.upper_arm_m.value == 0.25
    assert arm.hold_band_kg(0) == pytest.approx(1.0 / (9.81 * 0.25))
    assert round(arm.hold_band_kg(0), 3) == 0.408


def test_266_mm_of_travel_is_32_1_degrees_either_way():
    assert round(arm.swing_deg(), 1) == 32.1
    assert arm.sin_span() == pytest.approx(1.064)
    top = arm.swing_deg()
    travel = SPEC.upper_arm_m.value * (math.sin(math.radians(top)) - math.sin(math.radians(-top)))
    assert travel * 1000 == pytest.approx(SPEC.height_range_mm.value)


def test_two_10_kg_monitors_at_full_reach_put_118_7_nm_on_the_clamp():
    m = arm.pole_moment(10, 10, 0.55, 0.55)
    assert round(m, 1) == 118.7
    assert round(arm.monitor_moment(10, 10, 0.55, 0.55), 1) == 107.9
    assert round(arm.arm_moment(0.55, 0.55), 1) == 10.8


def test_two_u2724d_at_full_reach_put_59_2_nm_on_the_clamp():
    """The catalog item says 59.3, from adding the rounded 48.5 and 10.8.
    The unrounded sum is 48.452 + 10.791 = 59.243."""
    kg = RECORDS["U2724D"].panel_kg
    assert kg == 4.49
    m = arm.pole_moment(kg, kg, 0.55, 0.55)
    assert m == pytest.approx(59.2426, abs=1e-4)
    assert round(m, 1) == 59.2
    assert round(arm.monitor_moment(kg, kg, 0.55, 0.55), 1) == 48.5


def test_the_clamp_couple_is_1_19_kn_over_a_0_10_m_plate():
    assert SPEC.clamp_plate_m.value == 0.10
    force = arm.clamp_force(arm.pole_moment(10, 10, 0.55, 0.55))
    assert round(force / 1000, 2) == 1.19


def test_the_u2724d_fits():
    f = arm.fits(RECORDS["U2724D"])
    assert f.verdict == "fits" and not f.size_limits_disagree
    assert [c.passes for c in f.checks] == [True, True, True]
    assert "both of Dell's limits" in f.checks[0].text


def test_both_size_limits_are_reported_when_they_disagree():
    """A 31.5-inch monitor is inside Dell's 34 and outside Dell's 27. Both
    figures are in the reason and the verdict is not a plain "fits"."""
    f = arm.fits(RECORDS["U3225QE"])
    assert f.size_limits_disagree and f.verdict == "fits-by-one-limit"
    size = f.checks[0]
    assert size.passes is None
    assert "34 in." in size.text and "27 in." in size.text and "Dell's page gives both" in size.text
    assert SPEC.size_max_in_table.value == 27 and SPEC.size_max_in_description.value == 34


# --- the fit table follows from the data --------------------------------------

@pytest.mark.parametrize(
    "model, verdict, failing",
    [
        ("U2724D", "fits", []),
        ("U2723QE", "fits", []),
        ("U2725QE", "fits", []),
        ("P2726DEB", "fits", []),
        ("S2725QS", "fits", []),
        ("U3225QE", "fits-by-one-limit", []),
        ("AW3926QW", "out", ["size"]),
        ("U4025QW", "out", ["size"]),
        ("U5226KW", "out", ["size", "weight"]),
        ("UP3221Q", "out", ["weight"]),
    ],
)
def test_each_suite_monitor_gets_the_verdict_its_record_gives(model, verdict, failing):
    f = arm.fits(RECORDS[model])
    assert f.verdict == verdict
    assert [c.id for c in f.checks if c.passes is False] == failing


def test_every_mount_record_is_judged():
    assert len(RECORDS) == 17
    for record in RECORDS.values():
        assert arm.fits(record).verdict in {"fits", "fits-by-one-limit", "unknown", "out"}


def test_a_missing_vesa_pattern_is_not_stated_and_never_a_pass():
    up = RECORDS["UP3221Q"]
    vesa = arm.fits(up).checks[1]
    assert vesa.passes is None and "states no pattern" in vesa.text
    light = dataclasses.replace(up, panel_kg=5.0, diagonal_in=27.0)
    assert arm.fits(light).verdict == "unknown"


def test_a_monitor_under_the_minimum_is_out_because_it_rises():
    feather = dataclasses.replace(RECORDS["U2724D"], panel_kg=1.5)
    f = arm.fits(feather)
    assert f.verdict == "out" and "still lifts it" in f.checks[2].text
    assert arm.drift(1.5, 0.0, 0.0) == "rises"


def test_a_monitor_over_the_maximum_sinks_at_the_strongest_setting():
    assert arm.drift(12.95, 1.0, 0.0) == "sinks"
    assert "lets it sink" in arm.fits(RECORDS["U5226KW"]).checks[2].text


# --- balance -----------------------------------------------------------------

def test_the_balanced_mass_is_linear_from_2_2_to_10_kg():
    assert arm.balanced_mass(0.0) == 2.2 and arm.balanced_mass(1.0) == 10.0
    assert arm.balanced_mass(0.5) == pytest.approx(6.1)
    for kg in (2.2, 4.49, 7.0, 10.0):
        assert arm.balanced_mass(arm.setting_for(kg)) == pytest.approx(kg)
    with pytest.raises(ValueError):
        arm.setting_for(10.5)
    with pytest.raises(ValueError):
        arm.setting_for(2.0)
    with pytest.raises(ValueError):
        arm.balanced_mass(1.2)


@pytest.mark.parametrize("theta", [-32.14, -15.0, 0.0, 15.0, 32.14])
@pytest.mark.parametrize("kg", [2.2, 4.49, 10.0])
def test_one_setting_balances_at_every_height(kg, theta):
    """Both torques follow cos(theta), so the net is zero across the swing."""
    s = arm.setting_for(kg)
    assert arm.net_torque(kg, s, theta) == pytest.approx(0.0, abs=1e-9)
    assert arm.drift(kg, s, theta) == "holds"


def test_drift_follows_the_sign_of_the_mismatch():
    s = arm.setting_for(7.0)
    assert arm.drift(4.49, s, 0.0) == "rises"
    assert arm.net_torque(4.49, s, 0.0) == pytest.approx((7.0 - 4.49) * 9.81 * 0.25)
    s = arm.setting_for(4.49)
    assert arm.drift(10.0, s, 0.0) == "sinks"
    assert arm.net_torque(10.0, s, 0.0) == pytest.approx(-(10.0 - 4.49) * 9.81 * 0.25)


def test_the_hold_band_is_exactly_where_holding_stops():
    s = arm.setting_for(5.0)
    for theta in (0.0, 20.0, 32.14):
        band = arm.hold_band_kg(theta)
        assert arm.drift(5.0 + band * 0.999, s, theta) == "holds"
        assert arm.drift(5.0 + band * 1.001, s, theta) == "sinks"
        assert arm.drift(5.0 - band * 1.001, s, theta) == "rises"


def test_the_band_is_tightest_level_and_wider_at_the_ends():
    """A monitor a little off creeps at mid-height and may hold at the ends."""
    top = arm.swing_deg()
    assert arm.hold_band_kg(0) < arm.hold_band_kg(top) == pytest.approx(arm.hold_band_kg(-top))
    s = arm.setting_for(5.0)
    off = 5.0 + 0.45          # between the two bands
    assert arm.hold_band_kg(0) < 0.45 < arm.hold_band_kg(top)
    assert arm.drift(off, s, 0.0) == "sinks"
    assert arm.drift(off, s, top) == "holds" and arm.drift(off, s, -top) == "holds"


def test_the_torque_curve_spans_the_swing_and_peaks_level():
    curve = arm.torque_curve(4.49, arm.setting_for(4.49))
    thetas = [t for t, _, _ in curve]
    assert thetas[0] == pytest.approx(-arm.swing_deg()) and thetas[-1] == pytest.approx(arm.swing_deg())
    assert thetas[len(thetas) // 2] == pytest.approx(0.0)
    weights = [w for _, w, _ in curve]
    assert max(weights) == weights[len(weights) // 2] == pytest.approx(4.49 * 9.81 * 0.25)
    for _, w, s in curve:
        assert w == pytest.approx(s)


# --- the desk -----------------------------------------------------------------

def test_the_moment_is_monitors_plus_arms():
    for args in [(4.49, 4.49, 0.55, 0.55), (10, 4.49, 0.55, 0.3), (0, 0, 0.275, 0.275)]:
        assert arm.pole_moment(*args) == pytest.approx(
            arm.monitor_moment(*args) + arm.arm_moment(args[2], args[3])
        )


def test_arms_swung_opposite_ways_cancel():
    assert arm.pole_moment(5, 5, 0.55, 0.55, 1, -1) == pytest.approx(0.0)
    assert arm.pole_moment(10, 5, 0.55, 0.55, 1, -1) == pytest.approx(5 * 9.81 * 0.55)
    assert arm.clamp_force(-50.0) == arm.clamp_force(50.0)


def test_the_moment_scales_with_reach():
    full = arm.pole_moment(4.49, 4.49, 0.55, 0.55)
    half = arm.pole_moment(4.49, 4.49, 0.275, 0.275)
    assert half == pytest.approx(full / 2)


def test_the_example_desk_is_inside_the_quoted_clamp_limit():
    assert arm.desk_fits(30) and arm.desk_fits(53) and not arm.desk_fits(54)


# --- whose number is whose ------------------------------------------------------

FIGURES = {f.name: getattr(SPEC, f.name) for f in dataclasses.fields(SPEC) if f.name != "vesa_mm"}


def test_every_figure_says_whose_it_is():
    for name, fig in FIGURES.items():
        assert isinstance(fig, Figure), name
        assert fig.status in {"read", "quoted", "estimate"}, name
        assert fig.source.strip() and fig.printed.strip(), name


def test_dells_figures_cite_the_page_and_the_day_it_was_read():
    read = {n for n, f in FIGURES.items() if f.status == "read"}
    assert {"load_min_kg", "load_max_kg", "size_max_in_table", "size_max_in_description",
            "load_min_lb_table", "load_min_lb_description", "weight_lb"} <= read
    for name in read:
        assert "Dell US product page" in FIGURES[name].source and "2026-12-17" in FIGURES[name].source
    assert arm.PRODUCT_PAGE.startswith("https://www.dell.com/")


def test_the_four_figures_not_re_read_say_so():
    quoted = {n for n, f in FIGURES.items() if f.status == "quoted"}
    assert quoted == {"height_range_mm", "depth_range_mm", "clamp_desk_max_mm", "grommet_desk_max_mm"}
    for name in quoted:
        assert "000153027" in FIGURES[name].source
        assert "not re-read" in FIGURES[name].source and "403" in FIGURES[name].source


def test_the_five_estimates_are_labelled_estimates():
    est = {n for n, f in FIGURES.items() if f.status == "estimate"}
    assert est == {"upper_arm_m", "reach_m", "arm_mass_kg", "joint_friction_nm", "clamp_plate_m"}
    for name in est:
        assert "estimate" in FIGURES[name].source


def test_dells_two_minimum_loads_in_pounds_are_both_kept():
    assert SPEC.load_min_lb_description.value == 4.8
    assert SPEC.load_min_lb_table.value == 4.90
    # Both are roundings of 2.2 kg = 4.85 lb.
    assert round(2.2 / arm.KG_PER_LB, 2) == 4.85


def test_the_module_says_the_counterbalance_is_not_dells_stated_design():
    assert "not Dell's stated design" in arm.__doc__
