"""FastAPI app: serves the SafeBIOS map, verification trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, VERIFY_INTRO, VERIFY_INTRO_TITLE
from .catalog import CATALOG
from .challenge import compare_challenges
from .engine import CHECK_INTERVAL_MINUTES
from .evidence import NOTE as EVIDENCE_NOTE
from .evidence import evidence_for
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChallengeAnswer,
    EvidenceResponse,
    ScenarioInfo,
    TrustMap,
    UseCase,
    VerifyResponse,
    WindowAnswer,
    WindowRequest,
    WindowSummary,
    WindowTable,
)
from .scenarios import BASELINE, SCENARIOS, simulate_scenario
from .window import (
    BOOT_CHECK_DELAY_H,
    DOCUMENTED,
    HOURS_PER_DAY,
    WORKED_CASES,
    summary,
    window_mean,
)
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell SafeBIOS Inside",
    frontend_port=5260,
)


@app.get("/api/anatomy", response_model=TrustMap)
def get_anatomy(level: int = Level) -> TrustMap:
    return leveled(ANATOMY, level)


@app.get("/api/verify", response_model=VerifyResponse)
def get_verify(level: int = Level, scenario: str = Query(BASELINE)) -> VerifyResponse:
    # ?scenario= selects the offline-laptop trace (DCI-155); without it, or
    # with "baseline", the answer is unchanged.
    try:
        trace = simulate_scenario(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}") from None
    return leveled(
        VerifyResponse(
            trace=trace,
            scenario=None if scenario == BASELINE else scenario,
            viz=VIZ,
            intro_title=VERIFY_INTRO_TITLE,
            intro=VERIFY_INTRO,
        ),
        level,
    )


@app.get("/api/evidence", response_model=EvidenceResponse)
def get_evidence(scenario: str = Query(BASELINE)) -> EvidenceResponse:
    """Per trace step: which bytes of the image differ and how much of the
    SHA-512 digest differs with them (DCI-336). Its own route, so the trace's
    answer is unchanged."""
    try:
        trace = simulate_scenario(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}") from None
    return EvidenceResponse(steps=evidence_for(trace), note=EVIDENCE_NOTE)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/challenge", response_model=ChallengeAnswer)
def get_challenge(level: int = Level, challenge: str | None = Query(None)) -> ChallengeAnswer:
    """Three ways the check could ask for a measurement, against an attacker
    who can answer for the agent (TI-089). A threat model, not a trace."""
    try:
        answer = compare_challenges(challenge)
    except KeyError:
        raise HTTPException(404, f"unknown challenge {challenge!r}") from None
    return leveled(answer, level)


_WINDOW_NOTE = (
    "Model: checks every T hours, a check 15 minutes after each boot (boots "
    "random, at the stated rate), each check offline with the stated "
    "probability and not retried early. Offline checks are taken as "
    "independent, which understates the tail for a laptop away for days."
)
_TRACE_WORST_CASE_H = CHECK_INTERVAL_MINUTES / 60


@app.get("/api/window", response_model=WindowTable)
def get_window() -> WindowTable:
    """The blind window's worked table (DCI-155)."""
    return WindowTable(
        rows=[WindowSummary(**summary(T, b, q)) for T, b, q in WORKED_CASES],
        trace_worst_case_h=_TRACE_WORST_CASE_H,
        documented=DOCUMENTED,
        note=_WINDOW_NOTE,
    )


@app.post("/api/window", response_model=WindowAnswer)
def post_window(req: WindowRequest) -> WindowAnswer:
    """The blind window for one interval, boot rate and offline share."""
    rho = req.boots_per_day / HOURS_PER_DAY
    return WindowAnswer(
        summary=WindowSummary(**summary(req.interval_h, req.boots_per_day, req.offline_share)),
        trace_worst_case_h=_TRACE_WORST_CASE_H,
        mean_by_interval_h=[
            window_mean(float(T), rho, req.offline_share, BOOT_CHECK_DELAY_H)
            for T in range(1, 25)
        ],
        documented=DOCUMENTED,
        note=_WINDOW_NOTE,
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
