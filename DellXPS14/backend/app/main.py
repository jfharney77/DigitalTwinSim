"""FastAPI app: serves the XPS 14 board map, the day trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import (
    ANATOMY, DAY_INTRO, DAY_INTRO_TITLE, XPS13_INTRO, XPS13_INTRO_TITLE,
)
from .catalog import CATALOG
from .claims import claims, machines
from .engine import LIGHT_PACKAGE_CEILING_W, simulate
from .leveling import leveled, leveled_all
from .machines import MACHINES
from .models import (
    CatalogCategory, ClaimsResponse, DayResponse, LaptopAnatomy, MachineInfo, UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell XPS 14 Inside",
    frontend_port=5226,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(level: int = Level, machine: str = "xps14") -> DayResponse:
    if machine not in MACHINES:
        raise HTTPException(status_code=404, detail=f"unknown machine {machine!r}")
    title, intro = (
        (DAY_INTRO_TITLE, DAY_INTRO) if machine == "xps14"
        else (XPS13_INTRO_TITLE, XPS13_INTRO)
    )
    return leveled(
        DayResponse(
            viz=VIZ, trace=simulate(machine),
            battery_wh_full=MACHINES[machine]["battery_wh"][0],
            light_package_ceiling_watts=LIGHT_PACKAGE_CEILING_W,
            intro_title=title,
            intro=intro,
        ),
        level,
    )


@app.get("/api/machines", response_model=list[MachineInfo])
def get_machines() -> list[MachineInfo]:
    """The two laptops, every figure with the document it was read from."""
    return machines()


@app.get("/api/claims", response_model=ClaimsResponse)
def get_claims(level: int = Level) -> ClaimsResponse:
    """The claim ledger: Dell's two streaming claims as two average draws, and
    the difference split into rows, the last of them unexplained."""
    return leveled(claims(), level)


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
