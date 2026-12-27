"""FastAPI app: serves the PowerEdge R6715 anatomy, memory-population trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POPULATE_INTRO, POPULATE_INTRO_TITLE
from .catalog import CATALOG
from .engine import contrast, contrast_target_gb, kits, simulate, upgrade_plan
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    PopulateResponse,
    ServerAnatomy,
    UpgradeNotes,
    UpgradePlan,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .upgrade_notes import UPGRADE_NOTES
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R6715",
    frontend_port=5287,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/populate", response_model=PopulateResponse)
def get_populate(level: int = Level) -> PopulateResponse:
    return leveled(
        PopulateResponse(
            trace=simulate(),
            viz=VIZ,
            kits=kits(),
            contrast_target_gb=contrast_target_gb(),
            contrast=contrast(),
            intro_title=POPULATE_INTRO_TITLE,
            intro=POPULATE_INTRO,
        ),
        level,
    )


@app.get("/api/upgrades", response_model=UpgradePlan)
def get_upgrades(
    count: int = Query(...),
    dimm: int = Query(...),
    target: int | None = Query(None, ge=1),
) -> UpgradePlan:
    """Every Dell-allowed build reaching ``target`` GB from ``count`` modules
    of ``dimm`` GB; every allowed build when ``target`` is left out. A starting
    build Dell does not allow is a 404. Numbers only: the page's prose is at
    ``/api/upgrade-notes``."""
    try:
        return upgrade_plan(count, dimm, target or 0)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from None


@app.get("/api/upgrade-notes", response_model=UpgradeNotes)
def get_upgrade_notes(level: int = Level) -> UpgradeNotes:
    return leveled(UPGRADE_NOTES, level)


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
