"""FastAPI app: serves the H710 and A310 cluster map, the file trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import (
    CONSTANTS,
    POLICY,
    SCENARIO_ATIME_OFF,
    ceiling_sweep,
    pools,
    scenario_infos,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    AccessTimeResponse,
    CatalogCategory,
    ClusterAnatomy,
    NamespaceResponse,
    ScenarioInfo,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ, VIZ_ATIME_OFF

app = make_app(
    title="Dell PowerScale H710 and A310",
    frontend_port=5296,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


# No response_model: it would cut the scenario's two extra fields off the
# AccessTimeResponse it returns.
@app.get("/api/namespace", response_model=None)
def get_namespace(level: int = Level, scenario: str | None = None) -> NamespaceResponse:
    """The file trace. ``?scenario=<id>`` plays a what-if instead (ids from
    ``/api/scenarios``)."""
    if scenario is not None and scenario != SCENARIO_ATIME_OFF:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    tracking = scenario is None
    response = NamespaceResponse if tracking else AccessTimeResponse
    return leveled(
        response(
            viz=VIZ if tracking else VIZ_ATIME_OFF,
            trace=simulate(access_time_tracking=tracking),
            pools=pools(),
            policy=POLICY,
            constants=list(CONSTANTS.values()),
            ceiling_sweep=ceiling_sweep(),
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(scenario_infos(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
