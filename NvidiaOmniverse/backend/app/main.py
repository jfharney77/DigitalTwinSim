"""FastAPI app: serves the Omniverse / OpenUSD composition map, the compose
trace, catalog, and use cases. All content is static data + a pure engine — no state.

Every endpoint takes an optional ``level`` (1–5) that selects the reading
register of the prose: 1 opens up the jargon for a newcomer, 5 leaves it in
for a specialist. The default, 3, is the register the twin was written in,
so an unadorned request behaves exactly as it always did. Resolution
happens here rather than in the engine or the data modules, which keeps the
engine pure and the wire format unchanged — see ``leveling.py``.
"""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .classes import CLASSES, CLASSES_ID, simulate_classes
from .engine import simulate
from .flatten import FLATTEN_ID, FLATTENED, simulate_flattened
from .leveling import leveled, leveled_all
from .models import (
    BrokenReferenceResponse,
    CatalogCategory,
    ClassesResponse,
    ComposeResponse,
    FlattenResponse,
    ScenarioInfo,
    StageAnatomy,
    UseCase,
    VariantsResponse,
)
from .scenarios import (
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_broken_reference,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .variants import VARIANTS, VARIANTS_ID, simulate_variants
from .viz import VIZ

app = make_app(
    title="NVIDIA Omniverse Inside",
    frontend_port=5286,
    version="0.1.0",
)


@app.get("/api/anatomy", response_model=StageAnatomy)
def get_anatomy(level: int = Level) -> StageAnatomy:
    return leveled(ANATOMY, level)


@app.get(
    "/api/compose",
    response_model=(
        ComposeResponse
        | BrokenReferenceResponse
        | VariantsResponse
        | FlattenResponse
        | ClassesResponse
    ),
)
def get_compose(
    level: int = Level, scenario: str = DEFAULT_ID
) -> (
    ComposeResponse
    | BrokenReferenceResponse
    | VariantsResponse
    | FlattenResponse
    | ClassesResponse
):
    """The trace. With no ``scenario`` (or ``compose``) this is the
    composition exactly as before; ``?scenario=broken-reference`` serves the
    failure trace, whose states carry three extra fields, and
    ``?scenario=variants-and-payloads`` the variant-set and payload trace,
    ``?scenario=flattened-handoff`` the flattened copy beside the layers, and
    ``?scenario=inherits-and-specializes`` the class rule and the specialized
    default."""
    if scenario == DEFAULT_ID:
        return leveled(ComposeResponse(trace=simulate(), viz=VIZ), level)
    if scenario == SCENARIO_ID:
        return leveled(
            BrokenReferenceResponse(
                scenario=SCENARIO, trace=simulate_broken_reference(), viz=VIZ
            ),
            level,
        )
    if scenario == VARIANTS_ID:
        return leveled(
            VariantsResponse(scenario=VARIANTS, trace=simulate_variants(), viz=VIZ),
            level,
        )
    if scenario == FLATTEN_ID:
        return leveled(
            FlattenResponse(scenario=FLATTENED, trace=simulate_flattened(), viz=VIZ),
            level,
        )
    if scenario == CLASSES_ID:
        return leveled(
            ClassesResponse(scenario=CLASSES, trace=simulate_classes(), viz=VIZ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the composition, its failure, the
    variant sets and payloads, the flattened handoff, and the class rule."""
    return leveled_all([*SCENARIOS, VARIANTS, FLATTENED, CLASSES], level)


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
    the clock and drives the compose trace cursor from it."""
    return leveled(TOUR_RESPONSE, level)
