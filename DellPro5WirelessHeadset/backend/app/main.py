"""FastAPI app: serves the WL527 headset map, the pack trace, the planner,
catalog, use cases, and narrated tour. All content is static data + a pure
engine, no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import pack
from .anatomy import ANATOMY, PACK_INTRO, PACK_INTRO_TITLE
from .catalog import CATALOG
from .engine import FIGURES_NOTE, figures, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    HeadsetAnatomy,
    PackResponse,
    PlanResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro 5 Wireless ANC Headset Inside",
    frontend_port=5325,
)


@app.get("/api/anatomy", response_model=HeadsetAnatomy)
def get_anatomy(level: int = Level) -> HeadsetAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pack", response_model=PackResponse)
def get_pack(level: int = Level) -> PackResponse:
    return leveled(
        PackResponse(
            trace=simulate(),
            viz=VIZ,
            line=pack.line_rows(),
            line_note=pack.LINE_NOTE,
            figures=figures(),
            figures_note=FIGURES_NOTE,
            intro_title=PACK_INTRO_TITLE,
            intro=PACK_INTRO,
        ),
        level,
    )


@app.get("/api/plan", response_model=PlanResponse)
def get_plan(
    headset: str = Query(pack.DEFAULT_HEADSET),
    call_h: float = Query(pack.DEFAULT_CALL_H, ge=0, le=pack.MAX_WEEK_H),
    listen_h: float = Query(pack.DEFAULT_LISTEN_H, ge=0, le=pack.MAX_WEEK_H),
    anc: Literal["on", "off"] = Query(pack.DEFAULT_ANC),
    level: int = Level,
) -> PlanResponse:
    """The fade estimate for one headset and one week (``app/pack.py``).

    A headset Dell does not publish four run times for (the WL727) or an
    unknown id is a 404: the planner does not guess a talk time."""
    if headset not in pack.BY_ID or not pack.plannable(pack.BY_ID[headset]):
        raise HTTPException(status_code=404, detail=f"no planner for headset {headset!r}")
    return leveled(pack.plan_response(headset, call_h, listen_h, anc), level)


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
