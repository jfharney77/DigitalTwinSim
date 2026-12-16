"""Full-trace invariants for the Pro Rugged 12 Tablet shift engine. The claims
are recomputed from the trace's own numbers and from the constants, never
read back from a flag the engine set."""

from __future__ import annotations

import math

import pytest

import app.constants as constants
import app.engine as engine
from app.anatomy import ANATOMY
from app.engine import (
    AREA_M2,
    FACE_M2,
    POLICIES,
    SKIN_C,
    STRETCHES,
    ambient_contrast,
    as_held_angle,
    backlight_w,
    face_irradiance,
    floors_angle,
    heat_out_w,
    nits_for_readability,
    release_angle,
    shell_temperature_c,
    simulate,
    sun_angle,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=["cab", "shade", "sun", "rain", "return"], anatomy=ANATOMY)
TRACES = {p: simulate(p) for p in POLICIES}


def by_phase(policy: str, phase: str):
    (s,) = [s for s in TRACES[policy] if s.phase == phase]
    return s


@pytest.mark.parametrize("policy", POLICIES)
def test_trace_invariants(policy):
    assert_trace_invariants(TRACES[policy], PROFILE)
    assert_deterministic(lambda: simulate(policy))


def test_engine_and_constants_are_pure():
    assert_engine_is_pure(engine)
    assert_engine_is_pure(constants)


def test_unknown_policy_is_refused():
    with pytest.raises(ValueError):
        simulate("brightest")


def test_every_constant_names_a_source():
    assert constants.ALL
    for name, c in constants.ALL.items():
        assert c.source.strip() and c.unit, name
        if not c.estimated:
            assert any(k in c.source for k in ("dell.com", "intel.com", "CODATA", "computed")), name


def test_geometry_comes_from_the_box():
    """Six faces of 301 x 208 x 29.6 mm; one face of 301 x 208 mm."""
    assert math.isclose(AREA_M2, 2 * (0.301 * 0.208 + 0.301 * 0.0296 + 0.208 * 0.0296))
    assert math.isclose(FACE_M2, 0.301 * 0.208)
    assert 0.15 < AREA_M2 < 0.16


@pytest.mark.parametrize("policy", POLICIES)
def test_heat_balance_closes_every_stretch(policy):
    """What goes in is the sum of the four sources, and what leaves at the
    reported shell temperature equals it to a microwatt."""
    for s in TRACES[policy]:
        inflow = s.solar_w + s.cpu_w + s.backlight_w + s.platform_w
        assert math.isclose(s.heat_in_w, inflow, abs_tol=1e-12)
        out = heat_out_w(s.shell_c, s.ambient_c, s.convection_wm2k)
        assert abs(out - s.heat_in_w) < 1e-6, s.phase
        assert abs(s.convection_w + s.radiation_w - s.heat_out_w) < 1e-12


@pytest.mark.parametrize("policy", POLICIES)
def test_brightness_never_exceeds_what_was_wanted_or_the_panel(policy):
    for s in TRACES[policy]:
        assert s.nits_given <= s.nits_wanted + 1e-9 <= 1200 + 1e-9, s.phase
        assert math.isclose(s.backlight_w, backlight_w(s.nits_given))
        assert math.isclose(s.acr, ambient_contrast(s.nits_given, s.scene_lux))


@pytest.mark.parametrize("policy", POLICIES)
def test_the_shell_never_passes_the_skin_limit(policy):
    for s in TRACES[policy]:
        assert s.shell_c <= SKIN_C + 1e-6, s.phase


@pytest.mark.parametrize("policy", POLICIES)
def test_battery_falls_monotonically_with_no_charger(policy):
    trace = TRACES[policy]
    left = [s.battery_wh_left for s in trace]
    assert all(b <= a for a, b in zip(left, left[1:]))
    drawn = sum((s.cpu_w + s.backlight_w + s.platform_w) * s.duration_seconds / 3600 for s in trace)
    assert math.isclose(trace[-1].energy_wh_total, drawn)
    assert math.isclose(left[-1], 71.2 - drawn)
    assert all(s.limit != "battery" for s in trace)


@pytest.mark.parametrize("policy", POLICIES)
def test_every_stretch_lasts_three_time_constants(policy):
    """The trace reports steady states; that is honest only if each stretch
    is long enough for the shell to get there (e^-3 ≈ 5%)."""
    for s in TRACES[policy]:
        assert s.duration_seconds >= 3 * s.shell_time_constant_s, s.phase


@pytest.mark.parametrize("policy", POLICIES)
def test_shade_and_shelter_bind_nothing(policy):
    for phase in ("cab", "shade", "rain", "return"):
        s = by_phase(policy, phase)
        assert s.solar_w < 3.0
        assert s.limit == "none", phase
        assert s.cpu_w == s.cpu_wanted_w and s.nits_given == s.nits_wanted
        assert s.readable


def test_the_sun_binds_the_skin_under_both_policies():
    for policy in POLICIES:
        s = by_phase(policy, "sun")
        assert s.limit == "skin"
        assert abs(s.shell_c - SKIN_C) < 1e-6
        assert 10 < s.solar_w < 100, "tens of watts on the face"
        assert s.solar_w > s.cpu_wanted_w, "the sun takes more than the processor asks for"


def test_the_two_policies_give_up_different_things():
    screen = by_phase("screen-first", "sun")
    clock = by_phase("clock-first", "sun")
    # screen-first keeps the brightness readability asked for and cuts watts
    assert screen.nits_given == screen.nits_wanted and screen.readable
    assert screen.cpu_given_up_w > 3
    assert screen.cpu_w >= 8.0 - 1e-9
    # clock-first keeps the watts and dims below readable
    assert clock.cpu_given_up_w == 0 and clock.cpu_w == clock.cpu_wanted_w
    assert clock.nits_given < clock.nits_wanted and not clock.readable
    # both spend the same shell budget
    assert math.isclose(screen.heat_in_w, clock.heat_in_w, abs_tol=1e-6)


def test_readability_needs_most_of_the_panel_in_direct_sun():
    need = nits_for_readability(100_000)
    assert 900 < need < 1200
    assert math.isclose(ambient_contrast(need, 100_000), 3.0)


def test_hero_number_is_what_the_sun_and_screen_leave():
    """Processor watts in sun = what the shell sheds at the limit, less the
    sun, the platform and the backlight — recomputed here."""
    s = by_phase("screen-first", "sun")
    stretch = STRETCHES[s.step]
    capacity = heat_out_w(SKIN_C, stretch["ambient_c"], stretch["h"])
    left = capacity - s.solar_w - s.platform_w - s.backlight_w
    assert math.isclose(s.cpu_w, left, abs_tol=1e-9)
    assert 8.0 < s.cpu_w < 9.0


def test_junction_never_binds_on_the_default_workload():
    for policy in POLICIES:
        for s in TRACES[policy]:
            assert s.junction_c < 100.0
            assert math.isclose(s.junction_c, s.shell_c + 2.0 * s.cpu_w)


def test_model_md_hand_computed_steady_state():
    """MODEL.md works the shade stretch by hand: 16.19 W into a 25 °C breeze
    gives a shell at 30.07 °C. The engine must agree to 0.1 °C."""
    s = by_phase("screen-first", "shade")
    assert abs(s.heat_in_w - 16.19) < 0.01
    assert abs(s.shell_c - 30.07) < 0.1
    assert abs(shell_temperature_c(16.19, 25.0, 15.0) - 30.07) < 0.1


# --- turning the tablet out of the sun (TI-022) --------------------------------

def test_release_angle_at_the_trace_irradiance_and_in_clear_sun():
    assert 30 < release_angle(500) < 34
    assert 63 < release_angle(1000) < 67
    # both are the same face irradiance, reached from two different suns
    assert math.isclose(
        face_irradiance(release_angle(500), 500),
        face_irradiance(release_angle(1000), 1000),
        rel_tol=1e-9,
    )


@pytest.mark.parametrize("policy", POLICIES)
@pytest.mark.parametrize("direct", [500, 1000])
def test_at_the_release_angle_nothing_is_given_up(policy, direct):
    s = sun_angle(release_angle(direct), policy, direct)
    assert s["limit"] == "none" and not s["over_limit"]
    assert s["cpu"] == 12.0 and s["nits"] == s["want"]
    assert round(s["nits"]) == 1149
    assert math.isclose(s["shell"], SKIN_C, abs_tol=1e-6)
    assert sun_angle(release_angle(direct) - 0.01, policy, direct)["limit"] == "skin"


@pytest.mark.parametrize("policy", POLICIES)
def test_square_on_clear_sun_is_over_the_limit(policy):
    s = sun_angle(0, policy, 1000)
    assert s["over_limit"] and s["limit"] == "over-limit"
    assert s["cpu"] == 8.0 and s["nits"] == 200.0
    assert abs(s["shell"] - 53.6) < 0.05


def test_floors_angle_is_where_the_floors_start_to_hold():
    a = floors_angle(1000)
    assert 40 < a < release_angle(1000)
    assert not sun_angle(a, "screen-first", 1000)["over_limit"]
    assert sun_angle(a - 0.01, "screen-first", 1000)["over_limit"]
    assert floors_angle(500) == 0.0


def test_cos_sixty_is_half_the_irradiance():
    tilted = sun_angle(60, "screen-first", 1000)
    flat = sun_angle(0, "screen-first", 500)
    for key in ("solar", "cpu", "nits", "shell", "acr"):
        assert math.isclose(tilted[key], flat[key], rel_tol=1e-9), key
    assert math.isclose(as_held_angle(1000), 60.0)


@pytest.mark.parametrize("policy", POLICIES)
def test_the_as_held_angle_is_the_trace_sun_stretch(policy):
    s = sun_angle(as_held_angle(1000), policy, 1000)
    t = by_phase(policy, "sun")
    assert math.isclose(s["cpu"], t.cpu_w, rel_tol=1e-9)
    assert math.isclose(s["nits"], t.nits_given, rel_tol=1e-9)
    assert math.isclose(s["shell"], t.shell_c, rel_tol=1e-9)


@pytest.mark.parametrize("policy", POLICIES)
def test_tilting_away_never_heats_the_shell(policy):
    shells = [sun_angle(a, policy)["shell"] for a in range(81)]
    assert all(b <= a + 1e-9 for a, b in zip(shells, shells[1:]))


def test_sun_angle_refuses_nonsense():
    with pytest.raises(ValueError):
        sun_angle(91)
    with pytest.raises(ValueError):
        sun_angle(10, "brightest")
    with pytest.raises(ValueError):
        sun_angle(10, direct=-1)
    assert release_angle(100) == 0.0 and as_held_angle(100) is None
