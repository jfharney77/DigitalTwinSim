"""FastAPI app: serves the R770 server anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    NodeAnatomy,
    PowerOnResponse,
    RepairResponse,
    ScenarioInfo,
    TrainingCase,
    TrainingResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_SCENARIO,
    INTRO_TITLES,
    INTROS,
    SCENARIOS,
    SIMULATE,
)
from .training import (
    DEFAULT,
    POPULATIONS,
    REBOOTS_PER_YEAR,
    Population,
    population_for,
    training_seconds,
)
from .tour import TOUR_RESPONSE
from .viz import REPAIR_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerEdge R770 Inside",
    frontend_port=5227,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


def _population(dimms: str, ranks: str, warm: str) -> tuple[Population, bool]:
    """The build asked for. A value the model does not cover is a 404."""
    pop = (
        population_for(int(dimms), int(ranks))
        if dimms in ("16", "32") and ranks in ("1", "2")
        else None
    )
    if pop is None or warm not in ("0", "1"):
        raise HTTPException(
            status_code=404,
            detail="dimms is 16 or 32, ranks is 1 or 2, warm is 0 or 1",
        )
    return pop, warm == "1"


@app.get("/api/poweron", response_model=PowerOnResponse | RepairResponse)
def get_poweron(
    level: int = Level,
    scenario: str = DEFAULT_SCENARIO,
    dimms: str = str(DEFAULT.dimms),
    ranks: str = str(DEFAULT.ranks_per_dimm),
    warm: str = "0",
) -> PowerOnResponse | RepairResponse:
    """The power-on trace. ``?scenario=hpm-replaced`` or ``scm-replaced``
    serves a board replacement instead (``app/scenarios.py``).
    ``dimms``, ``ranks`` and ``warm`` set the memory training time of the
    power-on trace (``app/training.py``, estimates)."""
    population, reuse = _population(dimms, ranks, warm)
    if scenario in SIMULATE and (population != DEFAULT or reuse):
        raise HTTPException(
            status_code=404,
            detail="a memory population applies to the power-on trace only",
        )
    if scenario in SIMULATE:
        return leveled(
            RepairResponse(
                scenario=scenario,
                trace=SIMULATE[scenario](),
                viz=REPAIR_VIZ,
                intro_title=INTRO_TITLES[scenario],
                intro=INTROS[scenario],
            ),
            level,
        )
    if scenario != DEFAULT_SCENARIO:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        PowerOnResponse(
            trace=simulate(population, reuse),
            viz=VIZ,
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/training", response_model=TrainingResponse)
def get_training() -> TrainingResponse:
    """Memory training time for each build the page offers. Estimates."""
    return TrainingResponse(
        note=(
            "Every time is an estimate of this twin, fitted to the trace's "
            "illustrative 120 s for 32 dual-rank DIMMs. Real times also "
            "depend on the firmware, the memory speed and the BIOS settings."
        ),
        default_dimms=DEFAULT.dimms,
        default_ranks=DEFAULT.ranks_per_dimm,
        reboots_per_year=REBOOTS_PER_YEAR,
        cases=[
            TrainingCase(
                dimms=p.dimms,
                ranks_per_dimm=p.ranks_per_dimm,
                ranks_per_channel=p.ranks_per_channel,
                full_seconds=training_seconds(p),
                saved_seconds=training_seconds(p, warm=True),
            )
            for p in POPULATIONS
        ],
    )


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
