"""FastAPI app: serves the Pro Rugged 14 power map, the shift trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from twinkit.api import Level, make_app
from twinkit.battery import cold
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SHIFT_INTRO, SHIFT_INTRO_TITLE
from .builds import BUILDS, FACTS, SECOND_BAY, build_intro, build_shift, power_lost_at
from .catalog import CATALOG
from .cold_shift import (
    AMBIENT_C,
    BOOT_W,
    SPARES,
    caveats,
    cases,
    cold_tables,
    intro as cold_intro,
    provenance,
    run_cold,
    spare_temp,
    MODEL as COLD_MODEL,
)
from .engine import HANDOVER_WH, INSTALLED_WH_AT_START, PACK_WH_FULL, simulate
from .leveling import leveled, leveled_all
from .pool import DEFAULT_CHARGE_H, pool
from .models import (
    BuildShiftResponse,
    CatalogCategory,
    ColdShiftResponse,
    ColdTables,
    LaptopAnatomy,
    PoolRequest,
    PoolResponse,
    ShiftResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Rugged 14 Inside",
    frontend_port=5243,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


def _known(value: str, known, what: str) -> None:
    if value not in known:
        raise HTTPException(status_code=404, detail=f"unknown {what} {value!r}")


@app.get("/api/shift", response_model=None)
def get_shift(level: int = Level, model: str = "rb14250", second_bay: str = "pack") -> Any:
    """The shift. With no ``model`` or ``second_bay`` this is the Rugged 14 on
    two packs; anything else returns the same shape plus the build's facts."""
    _known(model, BUILDS, "model")
    _known(second_bay, SECOND_BAY, "second_bay")
    if model == "rb14250" and second_bay == "pack":
        return leveled(
            ShiftResponse(
                viz=VIZ, trace=simulate(),
                pack_wh_full=PACK_WH_FULL,
                installed_wh_at_start=INSTALLED_WH_AT_START,
                handover_wh=HANDOVER_WH,
                intro_title=SHIFT_INTRO_TITLE,
                intro=SHIFT_INTRO,
            ),
            level,
        )
    trace = build_shift(model, second_bay)
    title, body = build_intro(model, second_bay)
    return leveled(
        BuildShiftResponse(
            viz=VIZ, trace=trace,
            pack_wh_full=PACK_WH_FULL,
            installed_wh_at_start=PACK_WH_FULL if second_bay == "airbay" else INSTALLED_WH_AT_START,
            handover_wh=HANDOVER_WH,
            intro_title=title,
            intro=body,
            model=model,
            second_bay=second_bay,
            panel_label=BUILDS[model].panel_label,
            power_lost_at_seconds=power_lost_at(trace),
            unserved_wh_total=round(sum(s.unserved_wh for s in trace), 3),
            facts=FACTS[model],
        ),
        level,
    )


@app.get("/api/coldshift", response_model=ColdShiftResponse)
def get_coldshift(level: int = Level, spare: str = "pocket",
                  model: str = "rb14250") -> ColdShiftResponse:
    """The same schedule at -29 °C (the ``cold-shift`` scenario)."""
    _known(spare, SPARES, "spare")
    _known(model, BUILDS, "model")
    title, body = cold_intro(spare)
    outdoor = BUILDS[model].sun
    watts = round(outdoor["compute"] + outdoor["display"] + outdoor["radio"], 3)
    return leveled(
        ColdShiftResponse(
            viz=VIZ, trace=run_cold(spare, build_id=model),
            pack_wh_full=PACK_WH_FULL,
            installed_wh_at_start=INSTALLED_WH_AT_START,
            handover_wh=HANDOVER_WH,
            intro_title=title,
            intro=body,
            model=model,
            spare=spare,
            ambient_c=AMBIENT_C,
            spare_temp_c=round(spare_temp(spare), 2),
            boot_watts=BOOT_W,
            boot_threshold_c=round(cold.threshold_temp(COLD_MODEL, BOOT_W), 2),
            outdoor_watts=watts,
            outdoor_threshold_c=round(cold.threshold_temp(COLD_MODEL, watts), 2),
            cases=cases(spare, model),
            caveats=caveats(),
            provenance=provenance(),
        ),
        level,
    )


@app.get("/api/coldtables", response_model=ColdTables)
def get_coldtables() -> ColdTables:
    """The cold pack model's tables, computed here (spec_cold.md)."""
    return cold_tables()


@app.get("/api/pool", response_model=PoolResponse)
def get_pool(level: int = Level, laptops: int = 3, shifts: int = 3, bays: int = 1,
             packs: int = 10, charge_h: float = DEFAULT_CHARGE_H,
             outdoor_w: float = 17.0, cab_w: float = 8.5) -> PoolResponse:
    """The spare pool over a week (TI-023): packs pulled, queued, charged, shelved."""
    try:
        request = PoolRequest(laptops=laptops, shifts=shifts, bays=bays, packs=packs,
                              charge_h=charge_h, outdoor_w=outdoor_w, cab_w=cab_w)
    except ValueError as e:  # pydantic's ValidationError is one
        raise HTTPException(status_code=422, detail=str(e)) from e
    return leveled(pool(request), level)


@app.post("/api/pool", response_model=PoolResponse)
def post_pool(request: PoolRequest, level: int = Level) -> PoolResponse:
    """The same answer for a body. The hosted site has no backend: it answers
    a body no snapshot holds by running ``pool.py`` in the browser."""
    return leveled(pool(request), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)
