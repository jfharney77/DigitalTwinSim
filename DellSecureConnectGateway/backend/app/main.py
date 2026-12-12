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
from .leveling import leveled, leveled_all
from .models import CatalogCategory, GatewayMap, SupportResponse, UseCase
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


@app.get("/api/support", response_model=SupportResponse)
def get_support(
    level: int = Level,
    # Named as the query is spelled: twinkit.static_dispatch ignores aliases.
    requestAt: str | None = None,  # noqa: N803
    coverage: str | None = None,
    # Optional[int], not int | None: twinkit.static_dispatch (golden digests,
    # static hosting) only unwraps the typing.Union spelling.
    timeout: Optional[int] = Query(None, ge=1, le=10080),
) -> SupportResponse:
    """The fault's life. With none of the three optional parameters it is the
    trace as it has always been; with any of them, the approval's wait follows
    when the request arrives and who can answer (``coverage.py``)."""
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


@app.get("/api/coverage", response_model=CoverageResponse)
def get_coverage() -> CoverageResponse:
    """The approval wait across a week, per coverage preset (estimates)."""
    return coverage_table()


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
