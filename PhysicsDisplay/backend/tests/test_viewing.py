"""DCI-312: the Dell S3425DW class (``va-34c``), the first VA panel and the
first viewing-angle output. The item's acceptance list as tests.

The geometry is exact and is pinned twice: on the nominal 34-inch diagonal
the catalog item computed from, and on the width Dell's own pixel pitch
gives, which is the one the engine uses. The contrast law is an estimate and
its tables are pinned for the stated half-contrast angles.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app import viewing as V
from app.constants import CONSTANTS
from app.constants import value as C
from app.engine import CLASS_KEYS, DOWNSTREAM_PORTS, VIEWING_CLASSES, simulate
from app.main import app
from app.models import DisplayConfig, Scenario, SimEvent
from app.presets import GUIDED_SCENARIOS, MODEL_PRESETS, VA34
from app.validation import nameplate_check, validate
from twinkit.proptest import property_settings

CLIENT = TestClient(app)
VA = "va-34c"
#: Width from the nominal diagonal, as the catalog item computed it, mm.
NOMINAL_W = 34 * 25.4 * 3440 / math.hypot(3440, 1440)
#: Width from Dell's pixel pitch, the engine's, mm.
DELL_W = 3440 * 0.23175
R = 1800.0

#: The catalog item's geometry table: seat cm -> (flat, 1800R) degrees.
SPEC_ANGLES = {50: (38.5, 28.2), 60: (33.6, 22.7), 70: (29.6, 18.4),
               80: (26.5, 14.9), 100: (21.7, 9.8)}
#: Its contrast table: seat cm -> (VA flat, VA 1800R, IPS flat, IPS 1800R).
SPEC_CONTRAST = {60: (1070, 1644, 689, 829), 70: (1247, 1948, 740, 881),
                 80: (1414, 2213, 781, 918)}
#: The same on Dell's pixel pitch (0.6 mm wider): the figures the twin serves.
DELL_CONTRAST = {60: (1069, 1643, 689, 829), 70: (1246, 1947, 740, 881),
                 80: (1414, 2212, 781, 918)}

SEEN = ("seat_cm", "edge_angle_deg", "edge_contrast", "share_above_1500",
        "flat_edge_angle_deg", "flat_edge_contrast", "flat_share_above_1500")
WIRE = {"seatCm", "edgeAngleDeg", "edgeContrast", "shareAbove1500",
        "flatEdgeAngleDeg", "flatEdgeContrast", "flatShareAbove1500"}


def _last(cfg: DisplayConfig, **kw):
    return simulate(Scenario(config=cfg, duration_s=10, **kw))[0][-1]


# --- Geometry (exact) ---------------------------------------------------------

def test_the_panel_dimensions_follow_from_the_diagonal_and_from_the_pitch():
    assert NOMINAL_W == pytest.approx(796.6, abs=0.05)
    assert 34 * 25.4 * 1440 / math.hypot(3440, 1440) == pytest.approx(333.5, abs=0.05)
    assert NOMINAL_W / 3440 == pytest.approx(0.2316, abs=5e-5)
    assert V.half_angle(NOMINAL_W, R) == pytest.approx(12.68, abs=0.005)
    assert V.sagitta(NOMINAL_W, R) == pytest.approx(43.9, abs=0.05)
    # Dell's pitch gives a panel 0.6 mm wider, a 34.03-inch diagonal.
    assert C("va_panel_width_mm") == pytest.approx(DELL_W) == pytest.approx(797.22)
    assert C("va_panel_height_mm") == pytest.approx(1440 * 0.23175)
    assert math.hypot(3440, 1440) * 0.23175 / 25.4 == pytest.approx(34.03, abs=0.005)


@pytest.mark.parametrize("width", [NOMINAL_W, DELL_W], ids=["nominal", "dell-pitch"])
def test_the_geometry_table_is_reproduced_to_a_tenth_of_a_degree(width):
    for seat_cm, (flat, curved) in SPEC_ANGLES.items():
        assert V.edge_angle(width, None, seat_cm * 10) == pytest.approx(flat, abs=0.1)
        assert V.edge_angle(width, R, seat_cm * 10) == pytest.approx(curved, abs=0.1)


def test_the_closed_form_agrees_with_the_vectors_it_was_derived_from():
    """Rebuilt from coordinates: the point on the arc, its normal, the eye."""
    for seat in (300, 500, 700, 1000, 1800, 2000):
        for arc in (-398.61, -200.0, 0.0, 123.4, 398.61):
            th = arc / R
            px, pz = R * math.sin(th), R * (1 - math.cos(th))
            nx, nz = -math.sin(th), math.cos(th)
            ex, ez = -px, seat - pz
            want = math.degrees(math.acos(
                min(1.0, (nx * ex + nz * ez) / math.hypot(ex, ez))))
            assert V.curved_angle(arc, R, seat) == pytest.approx(want, abs=1e-6)


def test_at_the_radius_every_point_is_seen_square_on():
    for arc in (-398.61, -100.0, 0.0, 250.0, 398.61):
        assert V.curved_angle(arc, R, R) == 0.0
    assert V.edge_angle(DELL_W, R, R) == 0.0


def test_the_curve_does_nothing_vertically():
    assert V.flat_angle(333.5 / 2, 700) == pytest.approx(13.4, abs=0.05)
    row = V.seat_row(70, DELL_W, 333.72, R, 3000, 25, 1000, 50, 1500)
    assert row["verticalAngleDeg"] == 13.41


@given(seat=st.floats(300, 2000), frac=st.floats(-0.5, 0.5))
@property_settings()
def test_on_this_panel_the_curved_angle_is_never_above_the_flat_one(seat, frac):
    """Over the whole seat range the schema allows (30 to 200 cm)."""
    arc = DELL_W * frac
    assert V.curved_angle(arc, R, seat) <= V.flat_angle(arc, seat) + 1e-9


@given(radius=st.floats(800, 4000), ratio=st.floats(0.1, 1.9),
       frac=st.floats(-0.5, 0.5))
@property_settings()
def test_the_curve_helps_out_to_nearly_twice_its_radius(radius, ratio, frac):
    arc = DELL_W * frac
    seat = radius * ratio
    assert V.curved_angle(arc, radius, seat) <= V.flat_angle(arc, seat) + 1e-9


def test_from_beyond_twice_the_radius_the_curve_is_worse_than_flat():
    """The catalog item's "never above the flat one" has a limit: far enough
    behind the centre of curvature the edges have turned past the viewer. At
    exactly twice the radius the angle is half the arc angle; a flat panel's
    is a little less. Found by the property test (800 mm radius, 1584 mm)."""
    assert V.curved_angle(398.61, 800.0, 1584.0) > V.flat_angle(398.61, 1584.0)
    assert V.curved_angle(398.61, R, 2 * R) == pytest.approx(V.half_angle(DELL_W, R) / 2)
    assert V.curved_angle(398.61, R, 2 * R) > V.flat_angle(398.61, 2 * R)
    # 200 cm, the farthest seat the schema allows, is still inside it.
    assert V.curved_angle(398.61, R, 2000) < V.flat_angle(398.61, 2000)


@given(frac=st.floats(-0.5, 0.5), radius=st.floats(800, 4000))
@property_settings()
def test_zero_everywhere_at_the_centre_of_curvature(frac, radius):
    assert V.curved_angle(DELL_W * frac, radius, radius) == pytest.approx(0.0, abs=1e-9)


@given(seat=st.floats(300, 2000), frac=st.floats(0.001, 0.5))
@property_settings()
def test_a_very_large_radius_is_a_flat_panel(seat, frac):
    arc = DELL_W * frac
    assert V.curved_angle(arc, 1e9, seat) == pytest.approx(V.flat_angle(arc, seat), abs=1e-4)


# --- Contrast against angle (estimate) ----------------------------------------

def test_the_contrast_table_is_reproduced_for_the_stated_half_angles():
    for seat_cm, want in SPEC_CONTRAST.items():
        flat = V.edge_angle(NOMINAL_W, None, seat_cm * 10)
        curved = V.edge_angle(NOMINAL_W, R, seat_cm * 10)
        got = (V.contrast(flat, 3000, 25), V.contrast(curved, 3000, 25),
               V.contrast(flat, 1000, 50), V.contrast(curved, 1000, 50))
        assert tuple(round(g) for g in got) == want, seat_cm


def test_the_served_figures_are_on_dells_pixel_pitch():
    rows = {r["seatCm"]: r for r in CLIENT.get("/api/viewing").json()["table"]}
    for seat_cm, want in DELL_CONTRAST.items():
        r = rows[seat_cm]
        assert (r["flatContrast"], r["curvedContrast"], r["otherFlatContrast"],
                r["otherCurvedContrast"]) == want, seat_cm
    assert (rows[70]["flatAngleDeg"], rows[70]["curvedAngleDeg"]) == (29.66, 18.39)
    assert rows[180]["curvedAngleDeg"] == 0.0 and rows[180]["curvedContrast"] == 3000
    assert set(rows) == {50, 60, 70, 80, 100, 180}


def test_the_law_is_native_on_axis_half_at_phi_h_and_meets_the_178_degree_claim():
    assert V.contrast(0, 3000, 25) == 3000
    assert V.contrast(25, 3000, 25) == 1500
    # Dell lists 178°: by convention contrast is still 10:1 at 89° off axis.
    assert V.contrast(89, 3000, 25) == pytest.approx(219.4, abs=0.05) and 219 > 10
    assert V.contrast(89, 1000, 50) > 10


def test_share_of_the_width_at_1500_or_better():
    # A flat VA panel of this width at 70 cm: 82% (nominal), all of the curve.
    assert V.share_above(NOMINAL_W, None, 700, 3000, 25, 1500) == pytest.approx(0.82, abs=0.005)
    assert V.share_above(NOMINAL_W, R, 700, 3000, 25, 1500) == 1.0
    # The curve gives it up only close in.
    assert V.share_above(DELL_W, R, 500, 3000, 25, 1500) == pytest.approx(0.8523, abs=5e-4)
    assert V.share_above(DELL_W, R, 600, 3000, 25, 1500) == 1.0
    assert V.share_above(DELL_W, None, 900, 3000, 25, 1500) == 1.0
    assert V.share_above(DELL_W, None, 800, 3000, 25, 1500) < 1.0
    # A threshold above the native contrast is met nowhere.
    assert V.share_above(DELL_W, R, 700, 3000, 25, 3001) == 0.0


@given(seat=st.floats(300, 2000), radius=st.one_of(st.none(), st.floats(1000, 4000)),
       threshold=st.floats(200, 2999))
@property_settings()
def test_the_share_agrees_with_counting_points_across_the_width(seat, radius, threshold):
    """The closed form against a count over 4,001 points, sharing no code
    with it beyond the angle functions."""
    n = 4001
    hits = 0
    for i in range(n):
        offset = DELL_W * (i / (n - 1) - 0.5)
        phi = (V.flat_angle(offset, seat) if radius is None
               else V.curved_angle(offset, radius, seat))
        hits += V.contrast(phi, 3000, 25) >= threshold
    assert V.share_above(DELL_W, radius, seat, 3000, 25, threshold) == pytest.approx(
        hits / n, abs=2 / n + 1e-9)


def test_the_profile_is_symmetric_peaks_at_the_centre_and_ends_on_the_edge():
    for radius in (R, None):
        prof = V.contrast_profile(DELL_W, radius, 700, 3000, 25)
        assert len(prof) == V.PROFILE_COLUMNS == 41
        assert prof == prof[::-1] and prof[20] == 3000 == max(prof)
        assert prof[0] == round(V.contrast(V.edge_angle(DELL_W, radius, 700), 3000, 25))
        assert all(a <= b for a, b in zip(prof[:20], prof[1:21]))
    curved = V.contrast_profile(DELL_W, R, 700, 3000, 25)
    flat = V.contrast_profile(DELL_W, None, 700, 3000, 25)
    assert all(c >= f for c, f in zip(curved, flat))


# --- The class ---------------------------------------------------------------

def test_default_preset_reproduces_dells_operating_figure():
    s = _last(VA34)
    assert s.ac_power_w == C("va_operating_w") == 31
    assert s.electronics_w + s.backlight_w == s.dc_power_w


def test_hdr_content_reproduces_dells_hdr_on_mode_figure_and_is_not_limited():
    s = _last(VA34.model_copy(update={"content": "hdr"}))
    assert s.ac_power_w == C("va_hdr_operating_w") == 40
    assert s.limited is None and s.peak_nits is None


def test_it_is_edge_lit_so_dark_content_saves_nothing():
    bright = _last(VA34.model_copy(update={"content": "bright"}))
    dark = _last(VA34.model_copy(update={"content": "dark"}))
    assert bright.backlight_w == dark.backlight_w and dark.lit_fraction == 1.0


def test_the_hub_is_65_w_and_the_ports_are_clamped_to_their_ratings():
    s = _last(VA34.model_copy(update={
        "hub_laptop_w": 140,
        "downstream_w": {"usbc1": 100, "usba-bc": 100, "usba": 100, "tb4": 15}}))
    assert s.hub_out_w == 65 == C("va_hub_max_w")
    assert s.downstream_w == 15 + 7.5 + 4.5
    assert set(DOWNSTREAM_PORTS[VA]) == {"usbc1", "usba-bc", "usba"}
    rules = {v.rule_id: v for v in validate(Scenario(config=VA34.model_copy(update={
        "hub_laptop_w": 90, "downstream_w": {"usba-bc": 9, "tb4": 5}})))}
    assert rules["hub"].level == "error" and "65 W" in rules["hub"].message
    assert "7.5 W" in rules["downstream"].message and "tb4" in rules["downstream"].message


def test_every_port_loaded_stays_under_dells_175_w():
    n = nameplate_check(VA)
    assert n.ports_w == 65 + 15 + 7.5 + 4.5 == 92
    assert n.speakers_w == 10 and n.max_ac_w == 175
    assert n.ac_w == pytest.approx((9 + 24.37 * 1.075 + 92 / 0.9 + 10) / 0.88, abs=0.01)
    assert n.ac_w == 167.52 and n.within
    # The engine's own worst case (no speaker load in the trace) is lower still.
    s = _last(VA34.model_copy(update={
        "content": "hdr", "hub_laptop_w": 65,
        "downstream_w": {"usbc1": 15, "usba-bc": 7.5, "usba": 4.5}}))
    assert s.ac_power_w == 156.16 <= n.ac_w
    rule = next(v for v in validate(Scenario(config=VA34)) if v.rule_id == "nameplate")
    assert rule.level == "ok" and "167.52 W" in rule.message and "175 W" in rule.message


def test_the_nameplate_rule_fires_when_the_estimates_would_break_it(monkeypatch):
    assert not nameplate_check(VA, psu_efficiency=0.84).within
    assert not nameplate_check(VA, hub_efficiency=0.80).within
    monkeypatch.setitem(CONSTANTS, "psu_efficiency",
                        CONSTANTS["psu_efficiency"].model_copy(update={"value": 0.84}))
    rule = next(v for v in validate(Scenario(config=VA34)) if v.rule_id == "nameplate")
    assert rule.level == "error" and "over Dell's 175 W" in rule.message


def test_no_other_class_has_a_nameplate_rule():
    for model in CLASS_KEYS:
        if model == VA:
            continue
        rules = [v.rule_id for v in validate(Scenario(config=DisplayConfig(model=model)))]
        assert "nameplate" not in rules, model


# --- The seat -----------------------------------------------------------------

def test_with_no_seat_no_class_emits_a_viewing_key():
    for model in CLASS_KEYS:
        s = _last(DisplayConfig(model=model, local_dimming=model == "miniled-32"))
        assert not WIRE & set(s.model_dump(by_alias=True)), model
        assert all(getattr(s, f) is None for f in SEEN), model


def test_a_seat_puts_the_edge_in_the_trace():
    s = _last(VA34)
    assert s.model_dump(by_alias=True).keys() >= WIRE
    assert (s.seat_cm, s.edge_angle_deg, s.flat_edge_angle_deg) == (70, 18.39, 29.66)
    assert (s.edge_contrast, s.flat_edge_contrast) == (1946.9, 1246.1)
    assert (s.share_above_1500, s.flat_share_above_1500) == (1.0, 0.8189)
    # The room is dark in the preset, so the centre shows the native figure.
    assert s.contrast_seen == 3000 == C("va_native_contrast")


def test_only_the_class_with_a_listed_curvature_answers_a_seat():
    assert VIEWING_CLASSES == (VA,)
    for model in CLASS_KEYS:
        if model == VA:
            continue
        sc = Scenario(config=DisplayConfig(model=model, seat_cm=70,
                                           local_dimming=model == "miniled-32"),
                      duration_s=10, events=[SimEvent(at_s=5, action="set-seat", value=90)])
        trace, log, _ = simulate(sc)
        assert not WIRE & set(trace[-1].model_dump(by_alias=True)), model
        assert any("Seat ignored" in e.message for e in log), model
        seat = next(v for v in validate(sc) if v.rule_id == "seat")
        assert seat.level == "warning", model
    assert next(v for v in validate(Scenario(config=VA34))
                if v.rule_id == "seat").level == "ok"
    assert "seat" not in [v.rule_id for v in validate(Scenario())]


def test_the_seat_changes_nothing_but_the_viewing_fields():
    a = _last(VA34)
    b = _last(VA34.model_copy(update={"seat_cm": None}))
    da, db = a.model_dump(), b.model_dump()
    assert {k: v for k, v in da.items() if k not in SEEN} == {
        k: v for k, v in db.items() if k not in SEEN}


def test_lean_back_moves_the_seat_from_50_to_100_cm():
    g = next(x for x in GUIDED_SCENARIOS if x.id == "lean-back")
    trace, log, _ = simulate(g.scenario)
    assert [trace[t].seat_cm for t in (0, 49, 50, 100, 150, 200, 250, 300)] == [
        50, 50, 60, 70, 80, 90, 100, 100]
    angles = [trace[t].edge_angle_deg for t in (0, 50, 100, 150, 200, 250)]
    assert angles == sorted(angles, reverse=True) == [28.23, 22.73, 18.39, 14.92, 12.1, 9.78]
    assert all(s.edge_angle_deg <= s.flat_edge_angle_deg for s in trace)
    assert all(s.edge_contrast >= s.flat_edge_contrast for s in trace)
    assert len({s.ac_power_w for s in trace}) == 1   # the chair costs no watts
    assert sum("Seat now" in e.message for e in log) == 5
    # The numbers the narration quotes.
    text = " ".join(g.narration)
    for quoted in ("18.39°", "29.66°", "1,947:1", "1,246:1", "28.23°", "1,318:1",
                   "38.56°", "888:1", "9.78°", "2,602:1", "21.73°", "1,709:1"):
        assert quoted in text, quoted
    assert (round(trace[0].edge_contrast), round(trace[0].flat_edge_contrast)) == (1318, 888)
    assert (round(trace[250].edge_contrast), round(trace[250].flat_edge_contrast)) == (2602, 1709)
    # "holds 1,500:1 across its whole width from 60 cm back; a flat one needs 90 cm"
    assert [trace[t].share_above_1500 == 1.0 for t in (0, 50)] == [False, True]
    assert [trace[t].flat_share_above_1500 == 1.0 for t in (150, 200)] == [False, True]


def test_a_seat_event_is_clamped_to_the_schema_range():
    trace, _, _ = simulate(Scenario(config=VA34, duration_s=20, events=[
        SimEvent(at_s=5, action="set-seat", value=5),
        SimEvent(at_s=10, action="set-seat", value=900)]))
    assert (trace[5].seat_cm, trace[10].seat_cm) == (30, 200)
    assert CLIENT.post("/api/simulate", json={"config": {"model": VA, "seatCm": 20}}).status_code == 422


# --- The served table, the constants and the teaching layer ---------------------

def test_viewing_route_says_what_is_exact_and_what_is_an_estimate():
    body = CLIENT.get("/api/viewing").json()
    assert body["estimated"] is True and "estimate" in body["note"]
    assert body["model"] == VA and "S3425DW" in body["product"]
    assert (body["widthMm"], body["radiusMm"], body["nativeContrast"]) == (797.22, 1800, 3000)
    assert (body["halfAngleDeg"], body["sagittaMm"]) == (12.69, 44.0)
    assert (body["phiHalfDeg"], body["otherPhiHalfDeg"], body["threshold"]) == (25, 50, 1500)
    seats = [p["seatCm"] for p in body["profiles"]]
    assert seats == [float(s) for s in range(30, 201, 5)]
    assert all(len(p["curved"]) == len(p["flat"]) == body["columns"] == 41
               for p in body["profiles"])
    # The profile's ends are the trace's edge figures for the same seat.
    at70 = next(p for p in body["profiles"] if p["seatCm"] == 70)
    s = _last(VA34)
    assert (at70["curved"][0], at70["flat"][0]) == (
        round(s.edge_contrast), round(s.flat_edge_contrast))


def test_every_new_constant_has_a_source_and_the_half_angles_are_estimates():
    new = {k: v for k, v in CONSTANTS.items()
           if k.startswith(("va_", "ips_phi", "viewing_"))}
    assert len(new) == 21
    for name, c in new.items():
        assert c.source.strip() and c.blurb.strip() and c.unit, name
        assert c.estimated == c.source.startswith("estimate"), name
    assert CONSTANTS["va_phi_half_deg"].estimated and CONSTANTS["ips_phi_half_deg"].estimated
    for dell in ("va_operating_w", "va_max_ac_w", "va_standby_w", "va_hub_max_w",
                 "va_native_contrast", "va_white_nits", "va_curve_radius_mm"):
        assert not CONSTANTS[dell].estimated and "read 2026-12-19" in CONSTANTS[dell].source
    # The page's unit slip is quoted as printed, not silently corrected.
    assert "'40 kW'" in CONSTANTS["va_hdr_operating_w"].source


def test_the_preset_names_the_product_and_carries_a_seat():
    p = next(p for p in MODEL_PRESETS if p.id == VA)
    assert p.name == 'Curved 34" VA, USB-C 65 W' and "S3425DW-class" in p.blurb
    assert p.config.seat_cm == 70 and p.config.ambient_lux == 0


def test_unknown_port_names_are_refused_at_the_edge():
    r = CLIENT.post("/api/simulate", json={"config": {"model": VA, "downstreamW": {"hdmi": 5}}})
    assert r.status_code == 422


def test_viewing_module_is_pure():
    from twinkit.testing import assert_engine_is_pure
    assert_engine_is_pure(V)
