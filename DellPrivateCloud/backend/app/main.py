"""FastAPI app: serves the Private Cloud stack map, cloud trace, catalog,
and use cases. All content is static data + a pure engine — no state.

Every endpoint takes an optional ``level`` (1–5) that selects the reading
register of the prose: 1 opens up the jargon for a newcomer, 5 leaves it in
for a specialist. The default, 3, is the register the twin was written in,
so an unadorned request behaves exactly as it always did. Resolution
happens here rather than in the engine or the data modules, which keeps the
engine pure and the wire format unchanged — see ``leveling.py``.
"""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .cutover import CUTOVER_RESPONSE, CutoverResponse
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, CloudAnatomy, CloudResponse, UseCase
from .planner import GrowthPlan, PlanResponse, plan
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ
from .waves import WaveInputs, WaveResponse, plan_waves

app = make_app(
    title="Dell Private Cloud Inside",
    frontend_port=5198,
    version="0.2.0",
)


@app.get("/api/anatomy", response_model=CloudAnatomy)
def get_anatomy(level: int = Level) -> CloudAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/cloud", response_model=CloudResponse)
def get_cloud(level: int = Level) -> CloudResponse:
    return leveled(CloudResponse(viz=VIZ, trace=simulate()), level)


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
    the clock and drives the cloud trace cursor from it."""
    return leveled(TOUR_RESPONSE, level)


@app.get("/api/plan", response_model=PlanResponse)
def get_plan() -> PlanResponse:
    """Five years of growth bought both ways, at the default inputs."""
    return plan(GrowthPlan())


@app.post("/api/plan", response_model=PlanResponse)
def post_plan(inputs: GrowthPlan) -> PlanResponse:
    """The same planner with the reader's own growth rates and bay headroom."""
    return plan(inputs)


@app.get("/api/waves", response_model=WaveResponse)
def get_waves(level: int = Level) -> WaveResponse:
    """The host-by-host wave plan for the hypervisor switch, at the defaults."""
    return leveled(plan_waves(WaveInputs()), level)


@app.post("/api/waves", response_model=WaveResponse)
def post_waves(inputs: WaveInputs, level: int = Level) -> WaveResponse:
    """The same plan with the reader's own load, ceiling, share and wave length."""
    return leveled(plan_waves(inputs), level)


@app.get("/api/cutover", response_model=CutoverResponse)
def get_cutover(level: int = Level) -> CutoverResponse:
    """The switch step's cutovers as waves: no two instances of a service in
    one wave, service downtime read off the schedule, and the singletons'
    planned restarts beside it (DCI-329). The trace is unchanged."""
    return leveled(CUTOVER_RESPONSE, level)
