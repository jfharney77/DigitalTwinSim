"""FastAPI app: serves the PowerEdge R7715 anatomy, the licence trace and its
two alternative scenarios, the cost of any licence under a reader's own
assumptions, the catalog, use cases and the tour. Static data plus a pure
engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, LICENCE_INTRO, LICENCE_INTRO_TITLE
from .catalog import CATALOG
from .engine import STORY_ID, TRACES, answer, basis, crossovers, lines, menu_rows, simulate
from .leveling import leveled, leveled_all
from .models import (
    Assumptions,
    CatalogCategory,
    CostAnswer,
    CostRequest,
    LicenceResponse,
    MenuRow,
    ScenarioInfo,
    ServerAnatomy,
    UseCase,
)
from .scenarios import CONTRAST, SCENARIO_BY_ID, SCENARIOS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R7715",
    frontend_port=5334,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/licence", response_model=LicenceResponse)
def get_licence(level: int = Level, scenario: str = STORY_ID) -> LicenceResponse:
    """Nine licence prices and the processor each picks, with the eighteen
    cost lines and the crossovers computed from them. ``?scenario=with-liquid``
    prices liquid cooling into the hot parts; ``?scenario=cube-root`` is the
    catalog item's estimate. An unknown id is a 404."""
    info = SCENARIO_BY_ID.get(scenario)
    if info is None:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    a = TRACES[scenario][0]
    return leveled(
        LicenceResponse(
            scenario=info, trace=simulate(scenario), menu=menu_rows(), assumptions=a, basis=basis(a),
            lines=lines(a), crossovers=crossovers(a), contrast=CONTRAST, viz=VIZ,
            intro_title=LICENCE_INTRO_TITLE, intro=LICENCE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/menu", response_model=list[MenuRow])
def get_menu() -> list[MenuRow]:
    """The eighteen processors as Dell's and AMD's pages list them."""
    return menu_rows()


@app.post("/api/cost", response_model=CostAnswer)
def post_cost(req: CostRequest) -> CostAnswer:
    """Any licence under any assumptions the model takes: years, rate model,
    hardware basis, liquid cooling for the hot parts, an electricity price."""
    a = Assumptions(**req.model_dump(exclude={"licence_per_core_year"}))
    return answer(req.licence_per_core_year, a)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
