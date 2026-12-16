"""FastAPI app for the UltraSharp display simulator — the only impure
edge. ``POST /api/simulate`` takes a Scenario; GET runs the default so the
CustomerSetup liveness enrichment has something to read."""

from __future__ import annotations

from twinkit.api import Level, make_app

from .anatomy import ANATOMY
from .als import MID_CURVE, als_brightness
from .constants import CONSTANTS
from .engine import ALS_CLASSES, simulate
from .hdr import HDR_WINDOW
from .link import InputsResponse, inputs_for
from .leveling import leveled, leveled_all
from .models import (
    Explain,
    GuidedScenario,
    HdrWindow,
    ModelPreset,
    PanelMap,
    Scenario,
    SimResponse,
)
from .presets import EXPLAINS, GUIDED_SCENARIOS, MODEL_PRESETS
from .validation import validate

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
