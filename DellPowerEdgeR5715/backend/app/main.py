"""FastAPI app: serves the PowerEdge R5715 anatomy, the backup trace and its
alternative scenarios, every build's three clocks, the catalog, use cases and
the tour. Static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BACKUP_INTRO, BACKUP_INTRO_TITLE
from .catalog import CATALOG
from .engine import BUILDS, ESTIMATES, STORY_ID, build_rows, measured, processor_rows, scenario_clock, simulate
from .leveling import leveled, leveled_all
from .models import BackupResponse, BuildRow, CatalogCategory, ScenarioInfo, ServerAnatomy, UseCase
from .scenarios import CONTRAST, SCENARIO_BY_ID, SCENARIOS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R5715",
    frontend_port=5336,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/backup", response_model=BackupResponse)
def get_backup(level: int = Level, scenario: str = STORY_ID) -> BackupResponse:
    """A night's ingest, one restore and a full verify, with what binds each
    and the same build on each of Dell's four processors. ``?scenario=<id>``
    changes one thing about the build (``GET /api/scenarios``). An unknown id
    is a 404."""
    info = SCENARIO_BY_ID.get(scenario)
    if info is None:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    build = BUILDS[scenario]
    return leveled(
        BackupResponse(
            scenario=info, build=build, trace=simulate(scenario), clock=scenario_clock(scenario),
            processors=processor_rows(build), measured=measured(), estimates=ESTIMATES,
            contrast=CONTRAST, viz=VIZ, intro_title=BACKUP_INTRO_TITLE, intro=BACKUP_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/builds", response_model=list[BuildRow])
def get_builds() -> list[BuildRow]:
    """Every build the page's controls can reach, with its three times: four
    processors, three strip sizes, three link speeds, one or two ports and
    four verify read-thread counts."""
    return build_rows()


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
