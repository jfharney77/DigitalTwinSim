"""FastAPI app: serves the NativeEdge platform map, onboarding trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import availability, wan
from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    Availability,
    AvailabilityRequest,
    CatalogCategory,
    OnboardResponse,
    PlatformMap,
    ScenarioInfo,
    ScenarioResponse,
    UseCase,
    VoucherResponse,
    WanProvision,
    WanRequest,
)
from .scenarios import SCENARIOS, scenario_info, simulate_scenario
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ
from .voucher import COMPARISON, RENDEZVOUS, VOUCHER_MISSING

app = make_app(
    title="Dell NativeEdge Inside",
    frontend_port=5187,
)


@app.get("/api/anatomy", response_model=PlatformMap)
def get_anatomy(level: int = Level) -> PlatformMap:
    return leveled(ANATOMY, level)


@app.get(
    "/api/onboard",
    response_model=OnboardResponse | ScenarioResponse | VoucherResponse,
)
def get_onboard(
    level: int = Level, scenario: str | None = None
) -> OnboardResponse | ScenarioResponse | VoucherResponse:
    """The onboarding trace. Without ``scenario`` (or with the happy path's
    id) this is the zero-touch trace, byte-identical to what it always was;
    ``?scenario=attestation-fails`` serves the failure trace from
    ``app/scenarios.py`` in the additive ``ScenarioResponse`` shape, and
    ``?scenario=voucher-missing`` adds its own map block and comparison."""
    if scenario is None or scenario == SCENARIOS[0].id:
        return leveled(OnboardResponse(trace=simulate(), viz=VIZ), level)
    trace = simulate_scenario(scenario)
    info = scenario_info(scenario)
    if trace is None or info is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    if scenario == VOUCHER_MISSING:
        return leveled(
            VoucherResponse(
                scenario=info,
                trace=trace,
                extra_regions=[RENDEZVOUS],
                comparison=COMPARISON,
            ),
            level,
        )
    return leveled(ScenarioResponse(scenario=info, trace=trace), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces, the happy path first."""
    return leveled_all(SCENARIOS, level)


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


@app.get("/api/availability", response_model=Availability)
def get_availability(
    level: int = Level,
    mtbfHours: float = Query(availability.MTBF_HOURS, ge=1_000, le=1_000_000),
    repairHours: float = Query(availability.REPAIR_HOURS, ge=1, le=720),
    witnessAvailability: float = Query(availability.WITNESS_AVAILABILITY, ge=0.9, le=0.999999),
    witnessOutageHours: float = Query(availability.WITNESS_OUTAGE_HOURS, ge=0.1, le=168),
    sites: int = Query(availability.SITES, ge=1, le=100_000),
) -> Availability:
    """Downtime of one node, two, and two with a witness (DCI-210). Additive:
    the deployment trace is untouched."""
    return leveled(
        availability.build(
            mtbf_h=mtbfHours,
            repair_h=repairHours,
            witness_avail=witnessAvailability,
            witness_mttr_h=witnessOutageHours,
            sites=sites,
        ),
        level,
    )


@app.post("/api/availability", response_model=Availability)
def post_availability(req: AvailabilityRequest) -> Availability:
    """The same model for the panel's sliders. A POST so the hosted build can
    answer any slider position with this code."""
    return leveled(
        availability.build(
            mtbf_h=req.mtbf_hours,
            repair_h=req.repair_hours,
            witness_avail=req.witness_availability,
            witness_mttr_h=req.witness_outage_hours,
            sites=req.sites,
        ),
        req.level,
    )


@app.get("/api/wan", response_model=WanProvision)
def get_wan(
    level: int = Level,
    endpoints: int = Query(wan.DEFAULTS.endpoints, ge=1, le=16),
    imageGb: float = Query(wan.DEFAULTS.image_gb, ge=0.5, le=50),
    linkMbps: float = Query(wan.DEFAULTS.link_mbps, ge=10, le=10_000),
    upMin: float = Query(wan.DEFAULTS.up_min, ge=30, le=100_000),
    downMin: float = Query(wan.DEFAULTS.down_min, ge=0, le=1_440),
    reconnectS: float = Query(wan.DEFAULTS.reconnect_s, ge=0, le=600),
    installS: float = Query(wan.DEFAULTS.install_s, ge=0, le=200),
) -> WanProvision:
    """The provision step over a slow or failing WAN (DCI-265). Additive: the
    onboarding trace is untouched."""
    return leveled(
        wan.build(
            WanRequest(
                endpoints=endpoints,
                image_gb=imageGb,
                link_mbps=linkMbps,
                up_min=upMin,
                down_min=downMin,
                reconnect_s=reconnectS,
                install_s=installS,
            )
        ),
        level,
    )


@app.post("/api/wan", response_model=WanProvision)
def post_wan(req: WanRequest) -> WanProvision:
    """The same model for the panel's sliders. A POST so the hosted build can
    answer any slider position with this code."""
    return leveled(wan.build(req), req.level)
