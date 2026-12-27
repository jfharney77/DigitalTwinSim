"""FastAPI app for the client-device physics simulator: serves the
device maps, constants, presets, guided scenarios, explain entries, and
the simulator itself. The engine is pure; this file is the only impure
edge. ``POST /api/simulate`` takes a Scenario and returns the
deterministic trace; ``GET /api/simulate`` runs the default scenario."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app

from .aging import age_profile, info as aging_info
from .anatomy import MAPS, map_for
from .brandmap import BRAND_MAP
from .constants import (
    CONSTANTS,
    CONTACT_FORMULA_SOURCE,
    PSU_CURVE_SOURCE,
    PSU_EFFICIENCY_CURVE,
    SHELL_MATERIALS,
    SKIN,
    SKIN_EFFUSIVITY_RANGE,
    TOUCH_LIMITS_SOURCE,
    TOUCH_LIMITS_TS1,
    effusivity,
)
from .engine import simulate
from .labs import LABS, LABS_BY_ID, grade_scenario
from .media import MEDIA
from .leveling import leveled, leveled_all
from .models import (
    AgingInfo,
    AgingProfile,
    AgingResult,
    BrandMap,
    ConfigPreset,
    DeviceMap,
    Explain,
    GuidedScenario,
    PageIntro,
    Scenario,
    SimResponse,
    WorkloadPreset,
)
from .presets import AAA, AW_LAPTOP, PAGE_INTRO, CONFIG_PRESETS, EXPLAINS, GUIDED_SCENARIOS, READOUT_EXPLAINS, WORKLOAD_PRESETS
from .validation import validate
from twinkit.labs import Lab, LabResult

app = make_app(
    title="Client-Device Physics Simulator",
    frontend_port=5204,
)


@app.get("/api/anatomy", response_model=DeviceMap)
def get_anatomy(
    product: str = Query("alienware"),
    form_factor: str = Query("laptop", alias="formFactor"),
    level: int = Level,
    view: str | None = Query(None),
) -> DeviceMap:
    # `view` names a map id directly (aw-laptop / aw-desktop / promax). It
    # exists for the static build: snapshots are keyed by the Python parameter
    # name, which an aliased parameter such as formFactor cannot supply.
    if view is not None:
        if view not in MAPS:
            raise HTTPException(404, f"unknown map {view}")
        return leveled(MAPS[view], level)
    return leveled(map_for(product, form_factor), level)


@app.get("/api/anatomy/{map_id}", response_model=DeviceMap)
def get_anatomy_by_id(map_id: str, level: int = Level) -> DeviceMap:
    if map_id not in MAPS:
        raise HTTPException(404, f"unknown map {map_id}")
    return leveled(MAPS[map_id], level)


@app.get("/api/brandmap", response_model=BrandMap)
def get_brandmap(level: int = Level) -> BrandMap:
    """The 2025 client-brand map (physics_specs/10 §8) — the naming
    scheme this app's two products live inside."""
    return leveled(BRAND_MAP, level)


@app.get("/api/media")
def get_media(level: int = Level) -> dict[str, object]:
    """V1/V9 product media — photos/facsimiles with mandatory credits.
    Captions (the V10 x-ray text) are leveled like all teaching prose."""
    return {k: leveled(v, level).model_dump(by_alias=True) for k, v in MEDIA.items()}


def _material(m) -> dict[str, object]:
    return {
        "label": m.label,
        "kWPerMK": m.k_w_mk,
        "rhoKgPerM3": m.rho_kg_m3,
        "cJPerKgK": m.c_j_kgk,
        "effusivity": round(effusivity(m.k_w_mk, m.rho_kg_m3, m.c_j_kgk)),
        "effusivityUnit": "W·s^½/(m²·K)",
        "source": m.source,
        "estimated": m.estimated,
    }


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
    return {
        "constants": {
            k: v.model_dump(by_alias=True) for k, v in CONSTANTS.items()
        },
        "psuEfficiencyCurve": PSU_EFFICIENCY_CURVE,
        "psuCurveSource": PSU_CURVE_SOURCE,
        # DCI-105: what each shell material is, with where each row came from.
        "shellMaterials": {
            key: _material(m) for key, m in {**SHELL_MATERIALS, "skin": SKIN}.items()
        },
        "skinEffusivityRange": list(SKIN_EFFUSIVITY_RANGE),
        "contactFormulaSource": CONTACT_FORMULA_SOURCE,
        # Reference only: surface limits from a secondary source. The engine
        # applies none of them.
        "touchLimitsTs1": [
            {"contact": c, "metalC": m, "plasticC": pl} for c, m, pl in TOUCH_LIMITS_TS1
        ],
        "touchLimitsSource": TOUCH_LIMITS_SOURCE,
        "touchLimitsEnforced": False,
    }


@app.get("/api/presets/configs", response_model=list[ConfigPreset])
def get_config_presets() -> list[ConfigPreset]:
    return CONFIG_PRESETS


@app.get("/api/presets/workloads", response_model=list[WorkloadPreset])
def get_workload_presets() -> list[WorkloadPreset]:
    return WORKLOAD_PRESETS


@app.get("/api/scenarios", response_model=list[GuidedScenario])
def get_scenarios(level: int = Level) -> list[GuidedScenario]:
    return leveled_all(GUIDED_SCENARIOS, level)


@app.get("/api/intro", response_model=PageIntro)
def get_intro(level: int = Level) -> PageIntro:
    """The simulator page's opening paragraph and instrument glossary,
    leveled like the rest of the teaching prose."""
    return leveled(PAGE_INTRO, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS + READOUT_EXPLAINS, level)


def _run(scenario: Scenario) -> SimResponse:
    trace, log, summary = simulate(scenario)
    return SimResponse(
        validations=validate(scenario),
        trace=trace,
        log=log,
        summary=summary,
        boost_window_s=CONSTANTS["pl2_tau_s"].value,
        room_dba=(
            scenario.environment.room_dba
            if scenario.environment.room_dba is not None
            else CONSTANTS["room_dba"].value
        ),
    )


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario) -> SimResponse:
    return _run(scenario)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate() -> SimResponse:
    """Default scenario (Alienware laptop, AAA load) — zero-click first
    paint and the CustomerSetup-style GET liveness probe."""
    return _run(Scenario(config=AW_LAPTOP, workload=AAA))


# --- Graded labs (docs/LAB_PATTERN.md) -------------------------------------
# The API serves the labs and grades scenarios; the reference solutions and
# the gaming attempts in labs.py never leave the server.

@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    if lab_id not in LABS_BY_ID:
        raise HTTPException(404, f"unknown lab {lab_id}")
    return leveled(grade_scenario(lab_id, scenario), level)


# --- Battery aging (DCI-063) --------------------------------------------------
# Where the build panel's "battery health" comes from. Neither route touches
# the simulator: the panel uses an AgingResult only to set the slider.

@app.get("/api/aging", response_model=AgingInfo)
def get_aging(level: int = Level) -> AgingInfo:
    """The worked profiles with their results, the charge modes and the
    model's caveats."""
    return leveled(aging_info(), level)


@app.post("/api/age", response_model=AgingResult)
def post_age(profile: AgingProfile) -> AgingResult:
    try:
        return age_profile(profile)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None


# --- Dell Pro 24 All-in-One (DCI-162) and Pro Max 18 Plus (DCI-212) -----------

def _facts(facts: dict) -> dict[str, object]:
    def camel(k: str) -> str:
        head, *rest = k.split("_")
        return head + "".join(w.title() for w in rest)
    return {camel(k): f._asdict() for k, f in facts.items()}


@app.get("/api/pro24")
def get_pro24() -> dict[str, object]:
    """The all-in-one's figures with their sources, and what is not confirmed."""
    from .pro24 import FACTS, NOTES
    return {"facts": _facts(FACTS), "notes": NOTES}


@app.get("/api/pm18")
def get_pm18() -> dict[str, object]:
    """The Pro Max 18 Plus's figures with their sources."""
    from .pm18 import FACTS, NOTES, battery_test_average_w
    return {
        "facts": _facts(FACTS),
        "batteryTestAverageW": round(battery_test_average_w(), 1),
        "notes": NOTES,
    }


# --- Dell Pro Max 14 (DCI-157) -------------------------------------------------

@app.get("/api/pm14")
def get_pm14() -> dict[str, object]:
    """The Pro Max 14's sourced and estimated figures, the burst arithmetic
    on both adapters, and the pm14-burst scenario's counters (adapter W,
    battery assist W, minutes to the shutdown floor) at the burst and at the
    sustained point, read from the engine's own trace."""
    from .pm14 import FACTS, arithmetic, counters
    from .presets import PM14_100W, PM14_130W, STRESS

    def camel(d: dict) -> dict:
        def key(k: str) -> str:
            head, *rest = k.split("_")
            return head + "".join(w.title() for w in rest)
        return {key(k): v for k, v in d.items()}

    def run(cfg) -> dict[str, object]:
        trace, _, _ = simulate(Scenario(config=cfg, workload=STRESS, duration_s=180))
        pick = {"burst": trace[10], "sustained": trace[-1]}
        return {k: camel(counters(s, cfg)._asdict()) | {"systemW": s.system_power_w} for k, s in pick.items()}

    return {
        "facts": {camel({k: 0}).popitem()[0]: f._asdict() for k, f in FACTS.items()},
        "arithmetic": {
            str(int(cfg.charger_w)): camel(arithmetic(cfg.charger_w)._asdict()) for cfg in (PM14_100W, PM14_130W)
        },
        "simulated": {str(int(cfg.charger_w)): run(cfg) for cfg in (PM14_100W, PM14_130W)},
        "note": (
            "Arithmetic uses Intel's 115 W turbo and NVIDIA's 35-75 W GPU range; the simulator's "
            "burst is its generic 1.6 x sustained limit and its chassis budget a 16-inch one, so "
            "the simulated watts are smaller. The adapters, the sustained CPU and the configured "
            "GPU power are estimates."
        ),
    }


# --- Device sheets (DCI-317, DCI-292, DCI-287) --------------------------------

@app.get("/api/devices")
def get_devices() -> dict[str, object]:
    """Each added product's figures with their sources, what its vendor does
    not publish, and the arithmetic shown beside the simulator's numbers.
    One route for all of them: a new product is a row in app/devices.py."""
    from .constants import POSTURE_RULES
    from .devices import payload

    return payload() | {
        "postureRules": {
            k: {
                "label": r.label, "budgetFactor": r.budget_factor,
                "touchedSurface": r.touched_surface, "contactMinutes": r.contact_minutes,
                "intakeOpen": r.intake_open, "needsHinge": r.needs_hinge,
                "source": r.source, "estimated": r.estimated,
            }
            for k, r in POSTURE_RULES.items()
        },
    }
