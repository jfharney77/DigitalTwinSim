"""DCI-397: the U2724D class (``ipsblack-27qhd``) and the contrast the viewer
sees in a lit room. The item's acceptance list as tests, the pinned table
recomputed here from the law, and Hypothesis properties of the law itself."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

import app.contrast as contrast_module
from app.constants import CONSTANTS
from app.constants import value as C
from app.contrast import (
    NITS_PER_LUX,
    advantage,
    ambient_contrast,
    contrast_table,
    half_advantage_lux,
    reflected_nits,
)
from app.engine import (
    ALS_CLASSES,
    CLASS_KEYS,
    CONTRAST_CLASSES,
    DOWNSTREAM_PORTS,
    NO_HDR_CLASSES,
    class_value,
    simulate,
)
from app.main import app
from app.models import DisplayConfig, Scenario, SimEvent
from app.presets import EXPLAINS, GUIDED_SCENARIOS, MODEL_PRESETS, QHD27
from app.validation import validate
from twinkit.proptest import property_settings
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(app)
QHD = "ipsblack-27qhd"
PAGE = "Dell U2724D product page (US, read 2026-12-17)"
SEEN_FIELDS = ("white_nits", "reflected_nits", "black_nits", "contrast_seen",
               "contrast_seen_low", "contrast_seen_high", "contrast_ordinary_ips")
W, N, O, R = 350.0, 2000.0, 1000.0, 0.01   # Dell, Dell, estimate, estimate


def _last(cfg: DisplayConfig, **kw):
    return simulate(Scenario(config=cfg, duration_s=10, **kw))[0][-1]


# --- The law ------------------------------------------------------------------

def test_contrast_module_is_pure():
    assert_engine_is_pure(contrast_module)


def test_the_lambertian_factor_is_one_over_pi():
    assert NITS_PER_LUX == 1.0 / math.pi
    assert reflected_nits(300, 0.01) == pytest.approx(0.954930, abs=1e-6)


def test_dark_room_contrast_is_the_native_figure():
    assert ambient_contrast(W, N, 0, R) == 2000.0
    assert ambient_contrast(W, O, 0, R) == 1000.0
    # Whatever the brightness, including none.
    assert ambient_contrast(0.0, N, 0, R) == 2000.0
    # No light from the panel in a lit room: no contrast.
    assert ambient_contrast(0.0, N, 300, R) == 1.0


def test_the_office_figures():
    """350 nits, 300 lux, 1% reflectance: 310.6:1 against 268.9:1."""
    assert round(ambient_contrast(W, N, 300, R), 1) == 310.6
    assert round(ambient_contrast(W, O, 300, R), 1) == 268.9
    assert round(advantage(W, N, O, 300, R), 3) == 1.155
    # The band: twice and half the reflectance.
    assert round(ambient_contrast(W, N, 300, 0.005), 1) == 537.2
    assert round(ambient_contrast(W, N, 300, 0.02), 1) == 168.8


def test_the_table_is_recomputed_not_copied():
    rows = {r["lux"]: r for r in contrast_table(W, N, O, R, 0.005, 0.02)}
    assert list(rows) == [0.0, 10.0, 55.0, 300.0, 500.0]
    expect = {0.0: (2000.0, 1000.0, 2.0), 10.0: (1692.4, 916.7, 1.846),
              55.0: (1000.5, 667.0, 1.5), 300.0: (310.6, 268.9, 1.155),
              500.0: (199.0, 181.1, 1.099)}
    for lux, (seen, ordinary, adv) in expect.items():
        row = rows[lux]
        assert (row["contrast"], row["ordinary"], row["advantage"]) == (seen, ordinary, adv)
        # Independent arithmetic, written out.
        l_r = 0.01 * (54.97787143782138 if lux == 55.0 else lux) / math.pi
        assert row["contrast"] == round((350 + l_r) / (0.175 + l_r), 1)
        assert row["ordinary"] == round((350 + l_r) / (0.35 + l_r), 1)
        assert row["contrastHighReflectance"] <= row["contrast"] <= row["contrastLowReflectance"]


def test_half_the_advantage_is_gone_where_the_room_equals_the_panels_black():
    half = half_advantage_lux(W, N, R)
    assert round(half, 1) == 55.0
    assert reflected_nits(half, R) == pytest.approx(W / N)      # 0.175 nits
    assert advantage(W, N, O, half, R) == pytest.approx(1.5)
    assert round(half_advantage_lux(W, N, 0.005), 1) == 110.0
    assert round(half_advantage_lux(W, N, 0.02), 1) == 27.5
    # The same point whatever the other panel's contrast is.
    for other in (500.0, 1000.0, 1500.0):
        dark = N / other
        assert advantage(W, N, other, half, R) == pytest.approx(1 + (dark - 1) / 2)


def test_the_advantage_tends_to_one_as_the_room_brightens():
    values = [advantage(W, N, O, lux, R) for lux in (0, 10, 100, 1000, 1e4, 1e5, 1e7)]
    assert values[0] == 2.0
    assert all(a > b for a, b in zip(values, values[1:]))
    assert 1.0 < values[-1] < 1.0001


LUX = st.floats(0, 100000, allow_nan=False)
WHITE = st.floats(1, 2000, allow_nan=False)
NATIVE = st.floats(100, 1e6, allow_nan=False)
REFL = st.floats(0.001, 0.1, allow_nan=False)


@property_settings()
@given(WHITE, NATIVE, LUX, REFL)
def test_contrast_seen_is_between_one_and_the_native_figure(white, native, lux, refl):
    seen = ambient_contrast(white, native, lux, refl)
    assert 1.0 <= seen <= native * (1 + 1e-12)


@property_settings()
@given(WHITE, NATIVE, LUX, LUX, REFL)
def test_contrast_seen_never_rises_with_the_room_light(white, native, a, b, refl):
    lo, hi = sorted((a, b))
    assert ambient_contrast(white, native, hi, refl) <= (
        ambient_contrast(white, native, lo, refl) * (1 + 1e-12))


@property_settings()
@given(WHITE, NATIVE, LUX, REFL, REFL)
def test_a_more_reflective_screen_never_shows_more_contrast(white, native, lux, a, b):
    lo, hi = sorted((a, b))
    assert ambient_contrast(white, native, lux, hi) <= (
        ambient_contrast(white, native, lux, lo) * (1 + 1e-12))


@property_settings()
@given(WHITE, NATIVE, LUX, REFL)
def test_the_higher_contrast_panel_never_shows_less(white, native, lux, refl):
    adv = advantage(white, native, native / 2, lux, refl)
    assert 1.0 - 1e-12 <= adv <= 2.0 + 1e-12


@property_settings()
@given(st.integers(0, 100), LUX, st.sampled_from(["dark", "mixed", "bright", "hdr"]))
def test_the_trace_closes_on_the_law_at_any_brightness_and_room(pct, lux, content):
    s = _last(DisplayConfig(model=QHD, brightness_pct=pct, content=content,
                            local_dimming=False, ambient_lux=lux))
    assert s.white_nits == round(350 * pct / 100, 2)
    assert abs(s.black_nits - (s.white_nits / 2000 + s.reflected_nits)) <= 1.1e-4
    assert 1.0 <= s.contrast_seen_low <= s.contrast_seen <= s.contrast_seen_high <= 2000.0
    assert s.contrast_ordinary_ips <= s.contrast_seen
    assert s.contrast_seen == round(
        ambient_contrast(350 * pct / 100, 2000, lux, 0.01), 1)


# --- The class ----------------------------------------------------------------

def test_every_dell_figure_is_sourced_and_every_estimate_flagged():
    dell = {"qhd_operating_w": 23.9, "qhd_max_ac_w": 85, "qhd_standby_w": 0.5,
            "qhd_hub_max_w": 0, "qhd_downstream_usbc_w": 15, "qhd_white_nits": 350,
            "qhd_native_contrast": 2000, "qhd_hdr_boost": 1.0}
    for name, value in dell.items():
        c = CONSTANTS[name]
        assert c.value == value and not c.estimated and PAGE in c.source, name
    for name in ("qhd_electronics_w", "qhd_backlight_max_w", "qhd_backlight_ceiling_w",
                 "screen_reflectance", "screen_reflectance_low",
                 "screen_reflectance_high", "ordinary_ips_contrast"):
        c = CONSTANTS[name]
        assert c.estimated and "estimate" in c.source, name
    assert (C("screen_reflectance_low") < C("screen_reflectance")
            < C("screen_reflectance_high"))
    assert C("ordinary_ips_contrast") < C("qhd_native_contrast")


def test_the_default_preset_reproduces_dells_operating_figure():
    s = _last(QHD27)
    assert s.brightness_pct == 75 and s.auto_brightness_pct is None
    assert s.ac_power_w == C("qhd_operating_w") == 23.9


def test_the_class_never_passes_dells_maximum():
    cfg = QHD27.model_copy(update={"brightness_pct": 100, "content": "hdr",
                                   "hub_laptop_w": 140,
                                   "downstream_w": {"tb4": 100, "usbc1": 100, "usbc2": 100}})
    s = _last(cfg)
    assert s.hub_out_w == 0 and s.downstream_w == 15.0
    assert s.ac_power_w < C("qhd_max_ac_w")


def test_it_draws_less_than_the_other_27_inch_class():
    edge = _last(DisplayConfig(model="edge-27", local_dimming=False))
    assert _last(QHD27).ac_power_w < edge.ac_power_w
    assert C("qhd_max_ac_w") < C("edge_max_ac_w") / 2


def test_no_power_to_a_laptop():
    cfg = QHD27.model_copy(update={"hub_laptop_w": 65})
    trace, log, _ = simulate(Scenario(config=cfg, duration_s=10, events=[
        SimEvent(at_s=5, action="hub-plug", value=90)]))
    assert all(s.hub_out_w == 0 and s.hub_loss_w == 0 for s in trace)
    assert "data only" in log[0].message
    rules = {v.rule_id: v for v in validate(Scenario(config=cfg))}
    assert rules["hub"].level == "warning" and PAGE in rules["hub"].source
    assert {v.rule_id: v.level for v in validate(Scenario(config=QHD27))}["hub"] == "ok"
    assert DOWNSTREAM_PORTS[QHD] == {"usbc1": "qhd_downstream_usbc_w"}


def test_it_is_edge_lit_and_not_hdr():
    dark = _last(QHD27.model_copy(update={"content": "dark"}))
    bright = _last(QHD27.model_copy(update={"content": "bright"}))
    hdr = _last(QHD27.model_copy(update={"content": "hdr"}))
    assert dark.backlight_w == bright.backlight_w == hdr.backlight_w
    assert hdr.limited is None and hdr.peak_nits is None
    assert NO_HDR_CLASSES == (QHD,)
    warned = [v for v in validate(Scenario(config=QHD27.model_copy(
        update={"content": "hdr"}))) if v.rule_id == "hdr"]
    assert warned and warned[0].level == "warning" and "HDR" in warned[0].source
    body = CLIENT.get("/api/hdr-window").json()
    assert QHD not in [c["model"] for c in body["classes"]]


def test_dells_page_lists_a_sensor_so_auto_brightness_works():
    assert QHD in ALS_CLASSES
    auto = QHD27.model_copy(update={"auto_brightness": True, "ambient_lux": 1000})
    s = _last(auto)
    assert s.auto_brightness_pct == 100.0 and s.white_nits == 350.0
    dim = _last(auto.model_copy(update={"ambient_lux": 0}))
    # In the dark the sensor dims the white and the contrast is still native.
    assert dim.white_nits == 70.0 and dim.contrast_seen == 2000.0


# --- The trace ----------------------------------------------------------------

def test_the_preset_shows_2000_then_311_for_the_same_image():
    g = next(x for x in GUIDED_SCENARIOS if x.id == "office-vs-dark-room")
    trace, _, _ = simulate(g.scenario)
    dark, office = trace[149], trace[150]
    assert (dark.ambient_lux, dark.contrast_seen, dark.black_nits) == (0.0, 2000.0, 0.175)
    assert (office.ambient_lux, office.contrast_seen) == (300.0, 310.6)
    assert (office.reflected_nits, office.black_nits) == (0.9549, 1.1299)
    assert office.contrast_ordinary_ips == 268.9
    assert (office.contrast_seen_low, office.contrast_seen_high) == (168.8, 537.2)
    # The same image and the same watts on both sides of the switch.
    for name in ("white_nits", "ac_power_w", "backlight_w", "brightness_pct", "content"):
        assert getattr(dark, name) == getattr(office, name), name
    assert {s.contrast_seen for s in trace} == {2000.0, 310.6}


def test_a_contrast_class_always_carries_the_room():
    s = _last(DisplayConfig(model=QHD, local_dimming=False))
    assert s.ambient_lux == 300.0                     # the engine's stated default
    assert all(getattr(s, f) is not None for f in SEEN_FIELDS)
    assert s.white_nits == 262.5 and s.contrast_seen == 242.6


def test_asleep_there_is_no_picture_to_have_a_contrast():
    s = _last(QHD27, events=[SimEvent(at_s=5, action="standby")])
    assert not s.on and s.white_nits == 0.0
    assert s.black_nits == s.reflected_nits == 0.9549
    assert s.contrast_seen == s.contrast_seen_low == s.contrast_seen_high == 1.0


def test_no_other_class_gained_a_field():
    """Contrast is served only where a Dell page read for this twin lists
    both figures; every earlier class's trace is as it was."""
    # DCI-312 added the S3425DW class, whose Dell page lists both figures.
    assert CONTRAST_CLASSES == (QHD, "va-34c")
    for model in CLASS_KEYS:
        if model in CONTRAST_CLASSES:
            continue
        s = _last(DisplayConfig(model=model, local_dimming=model == "miniled-32",
                                ambient_lux=300))
        dumped = s.model_dump(by_alias=True)
        assert not {"whiteNits", "blackNits", "contrastSeen"} & set(dumped), model
        assert all(getattr(s, f) is None for f in SEEN_FIELDS), model


# --- The served table and the teaching layer ----------------------------------

def test_contrast_route_says_what_is_an_estimate():
    body = CLIENT.get("/api/contrast").json()
    assert body["estimated"] is True and "Estimate" in body["note"]
    assert (body["reflectance"], body["reflectanceLow"], body["reflectanceHigh"]) == (
        0.01, 0.005, 0.02)
    assert [c["model"] for c in body["classes"]] == [QHD, "va-34c"]
    cls = body["classes"][0]
    assert cls["model"] == QHD and cls["whiteNits"] == 350 and cls["nativeContrast"] == 2000
    assert (cls["halfAdvantageLux"], cls["halfAdvantageLuxLowReflectance"],
            cls["halfAdvantageLuxHighReflectance"]) == (55.0, 110.0, 27.5)
    assert [r["lux"] for r in cls["table"]] == [0.0, 10.0, 55.0, 300.0, 500.0]
    office = next(r for r in cls["table"] if r["lux"] == 300.0)
    assert (office["contrast"], office["ordinary"]) == (310.6, 268.9)
    curve = cls["curve"]
    assert [r["lux"] for r in curve] == [float(x) for x in range(0, 1001, 10)]
    seen = [r["contrast"] for r in curve]
    assert all(a > b for a, b in zip(seen, seen[1:]))


def test_the_preset_and_the_explain_entry_exist():
    preset = next(p for p in MODEL_PRESETS if p.id == QHD)
    assert preset.config == QHD27 and "U2724D-class" in preset.blurb
    entry = next(e for e in EXPLAINS if e.id == "ambient-contrast")
    assert "L_r = R × E / π" in entry.equation
    assert any("estimate" in i for i in entry.inputs)
    assert class_value(QHD, "white") == 350 and class_value(QHD, "contrast") == 2000
