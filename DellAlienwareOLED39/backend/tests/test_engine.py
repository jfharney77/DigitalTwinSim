"""Full-trace invariants for the AW3926QW session engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    DARK_PANEL_PHASES,
    ELECTRONICS_ON_W,
    FULL_FIELD_NITS,
    HUD_ZONE,
    LIMITER_WINDOWS,
    LIT_PHASES,
    PEAK_NITS,
    PHYSICAL_PIXELS,
    TOP_ROW,
    WATTS_PER_AVERAGE_NIT,
    ZONES,
    black,
    ceiling_for,
    drive,
    peak_available,
    simulate,
    uniform,
    white_window,
    _arena_scene,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "dark", "bright", "fast", "hud", "standby", "compensate"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
PIXEL_REGIONS = {r.id for r in ANATOMY.regions if r.kind == "pixels"}


def _phase(name: str):
    return next(s for s in simulate() if s.phase == name)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# --- the one idea: no backlight, so power is the floor plus the lit pixels ----

def test_backlight_watts_is_zero_on_every_step():
    for s in simulate():
        assert s.backlight_watts == 0, s.step


def test_panel_power_has_no_term_that_is_not_light_or_electronics():
    """If there were a backlight, panel power would exceed emission plus
    electronics. It never does: the two terms account for all of it."""
    for s in simulate():
        assert abs(s.panel_watts - (s.emission_watts + s.electronics_watts)) < 1e-6, s.step


def test_a_black_frame_costs_only_the_electronics_floor():
    """Black costs nothing: with the panel scanning an all-black frame, the
    light-making power is exactly zero and the draw is the floor alone."""
    d = drive(black(), "5k-165")
    assert d["emission_watts"] == 0
    assert d["average_nits"] == 0
    for s in simulate():
        if s.phase in DARK_PANEL_PHASES:
            assert s.emission_watts == 0, s.step
            assert s.panel_watts == s.electronics_watts, s.step


def test_emission_is_the_sum_over_lit_zones():
    """Recompute emission from each zone's delivered luminance: every zone
    pays for its own light, and a zone at 0 nits contributes exactly 0."""
    for s in simulate():
        by_zone = {z: WATTS_PER_AVERAGE_NIT * n / len(ZONES) for z, n in s.zone_nits.items()}
        assert abs(sum(by_zone.values()) - s.emission_watts) < 0.01, s.step
        for z, n in s.zone_nits.items():
            if n == 0:
                assert by_zone[z] == 0
        assert abs(s.average_nits - sum(s.zone_nits.values()) / len(ZONES)) < 0.01


def test_the_dark_scene_has_black_zones_that_cost_nothing():
    s = _phase("dark")
    for z in TOP_ROW:
        assert s.zone_nits[z] == 0
        assert z not in s.active_regions
    assert s.emission_watts < s.electronics_watts, "a dark scene should cost less light than electronics"


def test_power_is_monotone_in_picture_level():
    """Sweep a uniform field from black to a full-peak request, and a white
    window from 0% to 100% of the screen: light-making power never falls as
    the picture gets brighter or the bright part gets bigger."""
    uniform_sweep = [drive(uniform(n))["emission_watts"] for n in range(0, 1301, 10)]
    assert all(b >= a - 1e-6 for a, b in zip(uniform_sweep, uniform_sweep[1:]))
    window_sweep = [drive(white_window(i / 200))["emission_watts"] for i in range(0, 201)]
    assert all(b >= a - 1e-6 for a, b in zip(window_sweep, window_sweep[1:]))
    assert uniform_sweep[0] == 0 and window_sweep[0] == 0
    assert uniform_sweep[-1] > 10 * uniform_sweep[1]


def test_power_follows_the_picture_across_the_session():
    """Same panel, same settings: the white scene's emission is more than
    ten times the dark scene's."""
    dark, bright = _phase("dark"), _phase("bright")
    assert bright.emission_watts > 10 * dark.emission_watts
    assert bright.panel_watts == max(s.panel_watts for s in simulate())


def test_a_pixel_zone_is_lit_exactly_when_it_emits():
    for s in simulate():
        lit = PIXEL_REGIONS & set(s.active_regions)
        emitting = {z for z, n in s.zone_nits.items() if n > 0}
        assert lit == emitting, s.step


# --- the limiter: peak brightness is for small highlights only ----------------

def test_peak_brightness_applies_to_small_highlights_only():
    """A white window reaches the full peak only while it is small. At 1.5%
    and 3% of the screen (the reported windows) it gets 1,300 nits; at 10%
    and above it does not; a full screen gets the full-field figure."""
    assert peak_available(0.015) == PEAK_NITS
    assert peak_available(0.03) == PEAK_NITS
    for fraction in (0.10, 0.25, 0.50, 1.00):
        assert peak_available(fraction) < PEAK_NITS, fraction
    assert abs(peak_available(1.0) - FULL_FIELD_NITS) < 0.01
    sweep = [peak_available(i / 100) for i in range(1, 101)]
    assert all(b <= a + 1e-6 for a, b in zip(sweep, sweep[1:])), "ceiling must fall as the window grows"


def test_the_limiter_table_is_what_the_engine_does():
    for percent, nits, _basis in LIMITER_WINDOWS:
        assert abs(peak_available(percent / 100) - nits) < 0.5, percent


def test_the_limiter_ceiling_is_consistent_with_what_is_delivered():
    """The ceiling is a fixed point: it is the curve's value at the average
    the clipped picture actually delivers."""
    for s in simulate():
        if s.phase in LIT_PHASES:
            assert abs(ceiling_for(s.average_nits) - s.limiter_ceiling_nits) < 0.5 or (
                s.limiter_ceiling_nits == PEAK_NITS
            ), s.step
            assert s.peak_nits <= s.limiter_ceiling_nits + 1e-6
            assert s.limiter_active == (s.requested_peak_nits > s.limiter_ceiling_nits)


def test_the_dark_scene_highlight_reaches_peak_and_the_white_scene_does_not():
    dark, bright = _phase("dark"), _phase("bright")
    assert dark.requested_peak_nits == dark.peak_nits == PEAK_NITS
    assert not dark.limiter_active
    assert bright.requested_peak_nits == PEAK_NITS
    assert bright.limiter_active
    assert abs(bright.peak_nits - FULL_FIELD_NITS) < 0.1
    assert bright.average_nits < bright.requested_average_nits / 4
    for n in bright.zone_nits.values():
        assert abs(n - FULL_FIELD_NITS) < 0.1


# --- the 330 Hz mode: what changes and what does not --------------------------

def test_the_fast_mode_addresses_a_quarter_of_the_pixels_twice_as_often():
    fast, native = _phase("fast"), _phase("dark")
    assert (native.refresh_hz, fast.refresh_hz) == (165, 330)
    assert native.addressed_pixels == PHYSICAL_PIXELS == 5120 * 2160
    assert fast.addressed_pixels * 4 == native.addressed_pixels
    assert abs(fast.pixel_rate_mpps * 2 - native.pixel_rate_mpps) < 0.2


def test_every_emitter_is_accounted_for_in_every_lit_mode():
    """Addressed pixels times emitters per addressed pixel is the whole
    panel, in either mode: no emitter is left out of the picture."""
    for s in simulate():
        if s.phase in LIT_PHASES:
            assert s.addressed_pixels * s.emitters_per_addressed_pixel == PHYSICAL_PIXELS, s.step
        else:
            assert s.mode == "off" and s.addressed_pixels == 0


def test_the_mode_changes_nothing_about_the_light():
    """Drive the same picture in both modes: luminance, the limiter and the
    light-making power are identical; only the addressing differs."""
    a = drive(_arena_scene(), "5k-165")
    b = drive(_arena_scene(), "fhd-330")
    for key in ("zone_nits", "average_nits", "peak_nits", "limiter_ceiling_nits", "emission_watts"):
        assert a[key] == b[key], key
    assert a["addressed_pixels"] != b["addressed_pixels"]
    assert a["refresh_hz"] != b["refresh_hz"]
    fast = _phase("fast")
    assert abs(fast.emission_watts - b["emission_watts"]) < 0.01


# --- the price: wear --------------------------------------------------------

def test_wear_accumulates_only_in_lit_zones():
    """Each zone's wear grows by its delivered luminance times the hours it
    was held, so a zone at 0 nits adds exactly nothing."""
    prev = {z: 0.0 for z in ZONES}
    for s in simulate():
        hours = s.duration_seconds / 3600
        for z in ZONES:
            gained = s.zone_wear[z] - prev[z]
            assert abs(gained - s.zone_nits[z] * hours) < 0.01, (s.step, z)
            if s.zone_nits[z] == 0:
                assert gained == 0, (s.step, z)
        prev = dict(s.zone_wear)


def test_wear_never_falls():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        for z in ZONES:
            assert b.zone_wear[z] >= a.zone_wear[z]


def test_the_static_zone_leads_from_the_hud_step_on():
    """The burn-in mechanism: after the long static stretch the HUD zone has
    emitted more light than any other, by a wide margin. Before it, the
    lead belonged to wherever the brightest thing had been."""
    trace = simulate()
    hud_step = _phase("hud").step
    assert trace[hud_step - 1].lead_zone != HUD_ZONE
    for s in trace[hud_step:]:
        assert s.lead_zone == HUD_ZONE, s.step
        others = [w for z, w in s.zone_wear.items() if z != HUD_ZONE]
        assert s.zone_wear[HUD_ZONE] > 2 * max(others)
    assert trace[0].lead_zone is None


def test_the_hud_stretch_is_where_the_gap_opens():
    s = _phase("hud")
    hours = s.duration_seconds / 3600
    hud_gain = s.zone_nits[HUD_ZONE] * hours
    for z in ZONES:
        if z != HUD_ZONE:
            assert hud_gain > 4 * s.zone_nits[z] * hours


def test_the_wear_ledger_closes_against_the_energy_emitted():
    """Light is paid for twice. The energy turned into light equals the
    watts-per-nit constant times the mean zone wear, on every step: both
    ledgers count the same emitted light."""
    emitted = 0.0
    for s in simulate():
        emitted += s.emission_watts * s.duration_seconds / 3600
        assert abs(s.emission_wh - emitted) < 5e-3, s.step
        mean_wear = sum(s.zone_wear.values()) / len(ZONES)
        assert abs(s.emission_wh - WATTS_PER_AVERAGE_NIT * mean_wear) < 5e-3, s.step


def test_the_wall_energy_ledger_closes():
    drawn = 0.0
    for s in simulate():
        drawn += s.panel_watts * s.duration_seconds / 3600
        assert abs(s.wall_wh - drawn) < 5e-3, s.step
    assert simulate()[-1].wall_wh > simulate()[-1].emission_wh


def test_the_clock_is_the_sum_of_the_durations():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.elapsed_seconds == a.elapsed_seconds + a.duration_seconds


# --- looking after the pixels -------------------------------------------------

def test_the_compensation_cycle_runs_only_when_the_panel_is_dark():
    trace = simulate()
    running = [s for s in trace if s.compensation_running]
    assert [s.phase for s in running] == ["compensate"]
    for s in running:
        assert all(n == 0 for n in s.zone_nits.values())
        assert s.emission_watts == 0
        assert not PIXEL_REGIONS & set(s.active_regions)
        assert {"care", "tcon", "drivers"} <= set(s.active_regions)
    for s in trace:
        if s.emission_watts > 0:
            assert not s.compensation_running, s.step


def test_the_panel_is_dark_before_compensation_starts():
    trace = simulate()
    i = _phase("compensate").step
    assert trace[i - 1].phase == "standby" and trace[i - 1].emission_watts == 0


def test_compensation_hides_the_spread_and_refunds_no_wear():
    trace = simulate()
    i = _phase("compensate").step
    before, after = trace[i - 1], trace[i]
    assert before.uncompensated_spread > 500
    assert abs(
        before.uncompensated_spread
        - (max(before.zone_wear.values()) - min(before.zone_wear.values()))
    ) < 0.01
    assert after.uncompensated_spread == 0
    assert after.zone_wear == before.zone_wear
    assert (before.compensation_cycles, after.compensation_cycles) == (0, 1)


def test_the_spread_only_grows_until_it_is_compensated():
    trace = simulate()
    i = _phase("compensate").step
    spreads = [s.uncompensated_spread for s in trace[:i]]
    assert all(b >= a for a, b in zip(spreads, spreads[1:]))


def test_pixel_shift_runs_exactly_while_the_panel_is_lit():
    for s in simulate():
        assert s.pixel_shift_active == (s.emission_watts > 0), s.step
        assert ("care" in s.active_regions) == (s.pixel_shift_active or s.compensation_running)


def test_the_compensation_cycle_is_the_unique_longest_stage():
    """The honest cost of every pixel being its own light: time spent dark,
    looking after them."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "compensate"


def test_the_floor_is_the_same_whenever_the_panel_is_scanning():
    for s in simulate():
        if s.phase in LIT_PHASES:
            assert s.electronics_watts == ELECTRONICS_ON_W
        else:
            assert s.electronics_watts < ELECTRONICS_ON_W
