"""FastAPI app: serves the Pro Max Micro map, the render trace under each
adapter and sharing rule, catalog, use cases, and narrated tour. All content
is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import DEFAULT_SCENARIO, SCENARIOS, VOLUME_L, simulate
from .leveling import L, leveled, leveled_all
from .models import CatalogCategory, DeskAnatomy, RenderResponse, ScenarioInfo, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Max Micro",
    frontend_port=5306,
)

SCENARIO_INFO = [
    ScenarioInfo(
        id="render-280",
        title="Render on the 280 W adapter",
        summary=L(
            novice="The standard brick. Nothing runs short; heat trims the processor's sprint.",
            standard="The default adapter: over budget is 0 on every step, and the shared air caps the burst.",
            expert="280 W: over 0, CPU heat-capped in the burst.",
        ),
    ),
    ScenarioInfo(
        id="render-180",
        title="180 W what-if, processor first",
        summary="The burst asks 35.5 W beyond 180 W; the processor gives it back. Dell does not say this pairing is sold.",
    ),
    ScenarioInfo(
        id="render-180-gpu-first",
        title="180 W what-if, card first",
        summary="The same burst; the card gives back 35.5 W and the processor keeps its heat-capped sprint.",
    ),
    ScenarioInfo(
        id="render-180-proportional",
        title="180 W what-if, proportional",
        summary="The same burst; each chip gives back in proportion to what it asks.",
    ),
    ScenarioInfo(
        id="ports-loaded",
        title="180 W what-if with the ports charging",
        summary="27 W of charging from the front ports: the burst gives back more, and the card gives back 11 W for the rest of the render.",
    ),
    ScenarioInfo(
        id="burst-only",
        title="A 30 s compile, card idle",
        summary="One heat source, as on the Pro 5 Micro: the brick has room, and heat alone caps the burst.",
    ),
]

assert [s.id for s in SCENARIO_INFO] == list(SCENARIOS)


@app.get("/api/anatomy", response_model=DeskAnatomy)
def get_anatomy(level: int = Level) -> DeskAnatomy:
    return leveled(ANATOMY, level)


def render_response(scenario: str = DEFAULT_SCENARIO) -> RenderResponse:
    return RenderResponse(
        trace=simulate(scenario),
        viz=VIZ,
        scenario=scenario,
        adapter_rating_watts=SCENARIOS[scenario]["adapter"],
        volume_litres=VOLUME_L,
        intro_title=INTRO_TITLE,
        intro=INTRO,
    )


@app.get("/api/render", response_model=RenderResponse)
def get_render(level: int = Level, scenario: str = DEFAULT_SCENARIO) -> RenderResponse:
    """One render. With no ``scenario`` it runs on the 280 W adapter."""
    if scenario not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(render_response(scenario), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIO_INFO, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
