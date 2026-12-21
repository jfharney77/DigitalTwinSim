"""FastAPI app: serves the Secure Connect Gateway map, the support trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SUPPORT_INTRO, SUPPORT_INTRO_TITLE
from .catalog import CATALOG
from .coverage import (
    COVERAGES,
    DEFAULT_COVERAGE,
    DEFAULT_REQUEST_AT,
    CoverageResponse,
    coverage_table,
    parse_request_at,
    simulate_request,
)
from .engine import simulate
from . import heldline
from .heldline import HeldLineResponse
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    GatewayMap,
    RestartResponse,
    ScenarioInfo,
    SupportResponse,
    UseCase,
)
from . import restart
from .storm import StormResponse, storm_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Secure Connect Gateway Inside",
    frontend_port=5259,
)


@app.get("/api/anatomy", response_model=GatewayMap)
def get_anatomy(level: int = Level) -> GatewayMap:
    return leveled(ANATOMY, level)


@app.get("/api/support", response_model=SupportResponse | RestartResponse)
def get_support(
    level: int = Level,
    # Named as the query is spelled: twinkit.static_dispatch ignores aliases.
    requestAt: str | None = None,  # noqa: N803
    coverage: str | None = None,
    # Optional[int], not int | None: twinkit.static_dispatch (golden digests,
    # static hosting) only unwraps the typing.Union spelling.
    timeout: Optional[int] = Query(None, ge=1, le=10080),
    scenario: Optional[str] = None,
    transport: Optional[str] = None,
    outage: Optional[int] = Query(None, ge=1, le=restart.MAX_OUTAGE_S),
) -> SupportResponse | RestartResponse:
    """The fault's life. With none of the three optional parameters it is the
    trace as it has always been; with any of them, the approval's wait follows
    when the request arrives and who can answer (``coverage.py``)."""
    if scenario is not None:
        if scenario != restart.SCENARIO_ID:
            raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
        if (requestAt, coverage, timeout) != (None, None, None):
            raise HTTPException(422, "the approval parameters do not apply to a scenario")
        transport = transport or restart.DEFAULT_TRANSPORT
        if transport not in restart.TRANSPORTS:
            raise HTTPException(404, f"unknown transport {transport!r}")
        outage = restart.DEFAULT_OUTAGE_S if outage is None else outage
        return leveled(
            RestartResponse(
                scenario=scenario,
                transport=transport,
                outage_seconds=outage,
                retry_window_seconds=restart.RETRY_WINDOW_S,
                trace=restart.simulate_restart(transport, outage),
                viz=restart.VIZ,
                intro_title=restart.INTRO_TITLE,
                intro=restart.INTRO,
            ),
            level,
        )
    if transport is not None or outage is not None:
        raise HTTPException(422, "transport and outage need ?scenario=")
    if requestAt is None and coverage is None and timeout is None:
        trace = simulate()
    else:
        coverage = coverage or DEFAULT_COVERAGE
        request_at = requestAt or DEFAULT_REQUEST_AT
        if coverage not in COVERAGES:
            raise HTTPException(404, f"unknown coverage {coverage!r}")
        try:
            parse_request_at(request_at)
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        trace = simulate_request(coverage, request_at, timeout)
    return leveled(
        SupportResponse(
            trace=trace,
            viz=VIZ,
            intro_title=SUPPORT_INTRO_TITLE,
            intro=SUPPORT_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The failure traces ``/api/support?scenario=`` serves."""
    return leveled_all(restart.SCENARIOS, level)


@app.get("/api/coverage", response_model=CoverageResponse)
def get_coverage() -> CoverageResponse:
    """The approval wait across a week, per coverage preset (estimates)."""
    return coverage_table()


@app.get("/api/heldline", response_model=HeldLineResponse)
def get_heldline(
    level: int = Level,
    keepalive: Optional[int] = None,
    idle: Optional[str] = None,
) -> HeldLineResponse:
    """What keeps the 8443 line held (DCI-349): the whole table, and the row
    for one keep-alive and one firewall preset. Estimates; the trace is not
    touched."""
    keepalive = heldline.DEFAULT_KEEPALIVE_S if keepalive is None else keepalive
    idle = idle or heldline.DEFAULT_FIREWALL
    if keepalive not in heldline.KEEPALIVE_CHOICES_S:
        raise HTTPException(404, f"unknown keep-alive {keepalive!r}")
    if idle not in heldline.FIREWALLS:
        raise HTTPException(404, f"unknown firewall {idle!r}")
    return leveled(heldline.heldline_response(keepalive, idle), level)


@app.get("/api/storm", response_model=StormResponse)
def get_storm(level: int = Level) -> StormResponse:
    """The ``alert-storm`` scenario: the queue at each concurrency and uplink
    choice, and the default storm as a trace on the same map."""
    return leveled(storm_response(), level)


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
