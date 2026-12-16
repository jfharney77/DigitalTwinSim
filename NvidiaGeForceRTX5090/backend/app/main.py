"""FastAPI app: serves the GeForce RTX 5090 anatomy, power trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWER_INTRO, POWER_INTRO_TITLE
from .catalog import CATALOG
from .contact import connector_report
from .engine import sense_table, sharing_table, simulate
from .leveling import leveled, leveled_all
from .models import (
    CardAnatomy,
    CatalogCategory,
    ConnectorReport,
    PowerResponse,
    PsuPowerResponse,
    ScenarioInfo,
    ScenarioPowerResponse,
    UseCase,
)
from .psu import (
    SCENARIO_INFOS as PSU_SCENARIOS,
    SUPPLIES,
    psu_note,
    psu_table,
    simulate_psu,
    supply_row,
)
from .scenarios import (
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_half_seated,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import FAILURE_VIZ, PSU_VIZ, VIZ

app = make_app(
    title="NVIDIA GeForce RTX 5090 Inside",
    frontend_port=5267,
)


@app.get("/api/anatomy", response_model=CardAnatomy)
def get_anatomy(level: int = Level) -> CardAnatomy:
    return leveled(ANATOMY, level)


@app.get(
    "/api/power",
    response_model=PowerResponse | ScenarioPowerResponse | PsuPowerResponse,
)
def get_power(
    level: int = Level, scenario: str = DEFAULT_ID
) -> PowerResponse | ScenarioPowerResponse | PsuPowerResponse:
    """The trace. With no ``scenario`` (or ``fully-seated``) this is the
    power trace exactly as before; ``?scenario=half-seated-connector`` serves
    the failure trace, whose states carry the extra failure fields, and
    ``psu-rides-through`` / ``psu-trip`` play a 1 ms peak against a supply."""
    if scenario == DEFAULT_ID:
        return leveled(
            PowerResponse(
                trace=simulate(),
                viz=VIZ,
                sense_table=sense_table(),
                sharing=sharing_table(),
                intro_title=POWER_INTRO_TITLE,
                intro=POWER_INTRO,
            ),
            level,
        )
    if scenario == SCENARIO_ID:
        return leveled(
            ScenarioPowerResponse(
                scenario=SCENARIO,
                trace=simulate_half_seated(),
                viz=FAILURE_VIZ,
                sense_table=sense_table(),
                sharing=sharing_table(),
                intro_title=POWER_INTRO_TITLE,
                intro=POWER_INTRO,
            ),
            level,
        )
    if scenario in PSU_SCENARIOS:
        return leveled(
            PsuPowerResponse(
                scenario=PSU_SCENARIOS[scenario],
                trace=simulate_psu(scenario),
                viz=PSU_VIZ,
                sense_table=sense_table(),
                sharing=sharing_table(),
                intro_title=POWER_INTRO_TITLE,
                intro=POWER_INTRO,
                supply=supply_row(SUPPLIES[scenario]),
                psu_table=psu_table(),
                psu_note=psu_note(),
            ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the seated plug, its failure, and the
    1 ms peak against two supplies."""
    return leveled_all([*SCENARIOS, *PSU_SCENARIOS.values()], level)


@app.get("/api/connector", response_model=ConnectorReport)
def get_connector(level: int = Level) -> ConnectorReport:
    """The six 12 V paths with wire, temperature and wear (``app/contact.py``).
    Beside the trace: ``/api/power`` does not change."""
    return leveled(connector_report(), level)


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
