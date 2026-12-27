"""FastAPI app for the UltraSharp display simulator — the only impure
edge. ``POST /api/simulate`` takes a Scenario; GET runs the default so the
CustomerSetup liveness enrichment has something to read."""

from __future__ import annotations

from twinkit.api import Level, make_app

from .anatomy import ANATOMY
from .als import MID_CURVE, als_brightness
from .constants import CONSTANTS
from .contrast import contrast_curve, contrast_table, half_advantage_lux
from .engine import ALS_CLASSES, CONTRAST_CLASSES, VIEWING_CLASSES, class_value, simulate
from .hdr import HDR_WINDOW
from .response import RESPONSE
from .link import InputsResponse, inputs_for
from .leveling import leveled, leveled_all
from .models import (
    ContrastClass,
    ContrastResponse,
    Explain,
    GuidedScenario,
    HdrWindow,
    ModelPreset,
    PanelMap,
    ResponseMatrix,
    Scenario,
    SimResponse,
    ViewingProfile,
    ViewingResponse,
    ViewingRow,
)
from .presets import EXPLAINS, GUIDED_SCENARIOS, MODEL_PRESETS
from .validation import validate
from .viewing import (
    PROFILE_COLUMNS,
    PROFILE_SEATS_CM,
    TABLE_SEATS_CM,
    contrast_profile,
    half_angle,
    sagitta,
    seat_row,
)

app = make_app(
    title="UltraSharp Display Physics Simulator",
    frontend_port=5218,
)


@app.get("/api/anatomy", response_model=PanelMap)
def get_anatomy(level: int = Level) -> PanelMap:
    return leveled(ANATOMY, level)


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
    return {
        "constants": {
            k: v.model_dump(by_alias=True) for k, v in CONSTANTS.items()
        },
    }


@app.get("/api/presets/models", response_model=list[ModelPreset])
def get_model_presets() -> list[ModelPreset]:
    return MODEL_PRESETS


@app.get("/api/scenarios", response_model=list[GuidedScenario])
def get_scenarios(level: int = Level) -> list[GuidedScenario]:
    return leveled_all(GUIDED_SCENARIOS, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


@app.get("/api/link", response_model=dict[str, InputsResponse])
def get_link() -> dict[str, InputsResponse]:
    """DCI-062: per panel class with inputs recorded, each input's raw pixel
    rate against its link payload and Dell's own words for that input."""
    out: dict[str, InputsResponse] = {}
    # Classes with a recorded link budget; the U2724D's inputs are not modelled.
    for model in ("ipsblack-40", "ipsblack-27als"):
        resp = inputs_for(model)
        if resp is not None:
            out[model] = resp
    return out


@app.get("/api/als")
def get_als() -> dict[str, object]:
    """DCI-132: the auto-brightness law the engine uses. Every point is an
    estimate: Dell publishes no curve."""
    shift = CONSTANTS["als_range_shift_pct"].value
    return {
        "estimated": True,
        "source": ("estimate — Dell names Auto Brightness and its Low/Mid/High "
                   "range levels but publishes no curve"),
        "midCurve": [{"lux": x, "pct": y} for x, y in MID_CURVE],
        "rangeShiftPct": shift,
        "tauS": CONSTANTS["als_tau_s"].value,
        "classes": list(ALS_CLASSES),
        "table": [
            {"lux": lux, **{r: als_brightness(lux, r, shift) for r in ("low", "mid", "high")}}
            for lux in (0, 50, 100, 300, 500, 1000, 2000)
        ],
    }


@app.get("/api/contrast", response_model=ContrastResponse)
def get_contrast() -> ContrastResponse:
    """DCI-397: the contrast the viewer sees against the room's light, at
    full brightness, per class with a listed native contrast. The screen's
    reflectance is an estimate, so every row carries its band."""
    c = CONSTANTS
    refl, low, high = (c[k].value for k in (
        "screen_reflectance", "screen_reflectance_low", "screen_reflectance_high"))
    ordinary = c["ordinary_ips_contrast"].value
    classes = []
    for model in CONTRAST_CLASSES:
        white = class_value(model, "white")
        native = class_value(model, "contrast")
        args = (white, native, ordinary, refl, low, high)
        classes.append(ContrastClass(
            model=model, white_nits=white, native_contrast=native,
            half_advantage_lux=round(half_advantage_lux(white, native, refl), 1),
            half_advantage_lux_low_reflectance=round(
                half_advantage_lux(white, native, low), 1),
            half_advantage_lux_high_reflectance=round(
                half_advantage_lux(white, native, high), 1),
            table=contrast_table(*args), curve=contrast_curve(*args),
        ))
    return ContrastResponse(
        estimated=True,
        equation="C_seen = (L_w + L_r) / (L_w / C + L_r),  L_r = R × E / π",
        note=("Estimate: the screen's diffuse reflectance (1%, band 0.5% to "
              "2%) and the ordinary IPS panel's 1,000:1 are not Dell figures. "
              "White and native contrast are Dell's. Scattered room light "
              "only; a lamp's mirror image on the screen is not modelled."),
        reflectance=refl, reflectance_low=low, reflectance_high=high,
        ordinary_contrast=ordinary, classes=classes,
    )


@app.get("/api/viewing", response_model=ViewingResponse)
def get_viewing() -> ViewingResponse:
    """DCI-312: the curved VA class from a row of seats. The edge's viewing
    angle flat and curved (exact), the contrast the angle law gives there for
    this panel and for an ordinary IPS panel (estimates), and the contrast
    across the width for every seat from 30 to 200 cm."""
    c = CONSTANTS
    model = VIEWING_CLASSES[0]
    width = class_value(model, "width")
    height = c["va_panel_height_mm"].value
    radius = class_value(model, "radius")
    native = class_value(model, "contrast")
    phi_half = class_value(model, "phi_half")
    other = c["ordinary_ips_contrast"].value
    other_phi = c["ips_phi_half_deg"].value
    threshold = c["viewing_threshold_contrast"].value
    return ViewingResponse(
        estimated=True,
        equation=("tan φ = k sin θ / (1 − k cos θ), k = 1 − d/R, θ = s/R;  "
                  "CR(φ) = CR0 / (1 + (φ/φh)²)"),
        note=("The angles are exact geometry from Dell's pixel pitch, pixel "
              "count and 1800R. The contrast at an angle is an estimate: the "
              "half-contrast angles (25° for VA, 50° for IPS) and the ordinary "
              "IPS panel's 1,000:1 are not Dell figures, and no published "
              "angular measurement was found to set them. Dark room, viewer on "
              "the screen's axis, the same in every direction; a real VA panel "
              "loses contrast faster along some directions and also shifts "
              "its mid-greys, which is not modelled."),
        model=model, product="Dell S 34 USB-C Monitor - S3425DW (Dell 34 Plus USB-C Monitor)",
        width_mm=width, height_mm=height, radius_mm=radius,
        half_angle_deg=round(half_angle(width, radius), 2),
        sagitta_mm=round(sagitta(width, radius), 1),
        native_contrast=native, phi_half_deg=phi_half,
        other_contrast=other, other_phi_half_deg=other_phi,
        threshold=threshold, columns=PROFILE_COLUMNS,
        table=[ViewingRow(**seat_row(seat, width, height, radius, native, phi_half,
                                     other, other_phi, threshold))
               for seat in TABLE_SEATS_CM],
        profiles=[ViewingProfile(
            seat_cm=seat,
            curved=contrast_profile(width, radius, seat * 10.0, native, phi_half),
            flat=contrast_profile(width, None, seat * 10.0, native, phi_half))
            for seat in PROFILE_SEATS_CM],
    )


@app.get("/api/response", response_model=ResponseMatrix)
def get_response(level: int = Level) -> ResponseMatrix:
    """DCI-313: the VA class's grey-to-grey matrix in Dell's three response
    settings, from the director model with estimated constants and estimated
    overdrive strengths. Read by no trace, scenario or lab."""
    return leveled(RESPONSE, level)


@app.get("/api/hdr-window", response_model=HdrWindow)
def get_hdr_window(level: int = Level) -> HdrWindow:
    """TI-032: achievable HDR luminance against the share of the screen lit,
    2 to 100 percent, per panel class."""
    return leveled(HDR_WINDOW, level)


def _run(scenario: Scenario) -> SimResponse:
    trace, log, summary = simulate(scenario)
    return SimResponse(
        validations=validate(scenario),
        trace=trace,
        log=log,
        summary=summary,
    )


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario) -> SimResponse:
    return _run(scenario)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate() -> SimResponse:
    """Default scenario — the mini-LED panel on mixed content."""
    from .presets import MINILED

    return _run(Scenario(config=MINILED))


# Graded labs (docs/LAB_PATTERN.md). app/labs.py is pure; this is its HTTP edge.
from fastapi import HTTPException  # noqa: E402
from twinkit.labs import Lab, LabResult  # noqa: E402

from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario. Reference
    solutions stay server-side."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    """Run the learner's scenario through the engine and grade the trace.
    Stateless and deterministic; the prose in the result is leveled."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)
