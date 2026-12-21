"""FastAPI app: serves the Data Lakehouse query-path map, the federated query
trace, catalog, use cases, and narrated tour. All content is static data + a
pure engine — no state."""

from __future__ import annotations

from fastapi import Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, QUERY_INTRO, QUERY_INTRO_TITLE
from .catalog import CATALOG
from .compaction import DEFAULT_LOAD, CompactionResponse, TableLoad, answer
from .engine import LEDGER, SQL, simulate
from .exchange import MEMORY_LIMIT_GB, ExchangeResponse, Plan
from .exchange import answer as exchange_answer
from .joins import BROADCAST_CAP_MB, DEFAULT_STATS, JoinsResponse
from .joins import answer as joins_answer
from .leveling import L, leveled, leveled_all
from .models import CatalogCategory, LakehouseAnatomy, QueryResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Data Lakehouse",
    frontend_port=5231,
)


@app.get("/api/anatomy", response_model=LakehouseAnatomy)
def get_anatomy(level: int = Level) -> LakehouseAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/query", response_model=QueryResponse)
def get_query(level: int = Level) -> QueryResponse:
    return leveled(
        QueryResponse(
            trace=simulate(),
            viz=VIZ,
            ledger=LEDGER,
            sql=SQL,
            intro_title=QUERY_INTRO_TITLE,
            intro=QUERY_INTRO,
        ),
        level,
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


# The counterfactual's map, for the side-by-side view (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)


COMPACTION_NOTE = L(
    standard=(
        "A table fed by a stream gains small files in its newest partition, "
        "the one most queries read, so partition pruning does not avoid them. "
        "Rewriting them costs a job; leaving them costs every query. The best "
        "interval balances the two and grows with the square root of the job's "
        "cost. It minimises worker time, not waiting, so a limit on the extra "
        "wait is a second, separate bound. Every rate here is illustrative, "
        "and manifests and delete files, which pile up too, are not counted."
    ),
    novice=(
        "Data that arrives all day is written as many small files. Each query "
        "has to open every one of them, which wastes time. Tidying up, which "
        "means merging the small files into a few large ones, also takes work. "
        "Tidy too often and the tidying is the waste; tidy too rarely and the "
        "queries are. There is a best spacing between the two. New data is what "
        "people ask about most, so skipping old months does not help. All the "
        "rates on this panel are made-up examples."
    ),
    expert=(
        "EOQ: J(T) = K/T + aT/2, a = qfcr, T* = sqrt(2K/a). All rates "
        "illustrative; manifest growth and delete files not modelled."
    ),
)


@app.get("/api/compaction", response_model=CompactionResponse)
def get_compaction(
    level: int = Level,
    files_per_h: float = Query(DEFAULT_LOAD.files_per_h, ge=1, le=5000),
    hot_share: float = Query(DEFAULT_LOAD.hot_share, ge=0.01, le=1),
    compaction_cost_s: float = Query(DEFAULT_LOAD.compaction_cost_s, ge=1, le=100_000),
    interval_h: float | None = Query(None, ge=0.05, le=48),
) -> CompactionResponse:
    """DCI-185, opt-in: what small files cost between rewrites of the table."""
    load = TableLoad(files_per_h=files_per_h, hot_share=hot_share,
                     compaction_cost_s=compaction_cost_s)
    return leveled(answer(load, interval_h, note=COMPACTION_NOTE), level)


@app.get("/api/exchange", response_model=ExchangeResponse)
def get_exchange(
    level: int = Level,
    customers: Plan | None = Query(None),
    returns: Plan | None = Query(None),
    limit_gb: float = Query(MEMORY_LIMIT_GB, ge=0.1, le=512),
) -> ExchangeResponse:
    """TI-069, opt-in: what the two joins move between workers."""
    asked = {k: v for k, v in (("customers", customers), ("returns", returns)) if v}
    return leveled(exchange_answer(asked, limit_gb), level)


@app.get("/api/joins", response_model=JoinsResponse)
def get_joins(
    level: int = Level,
    returns_stats: bool = Query(DEFAULT_STATS["returns"]),
    broadcast_cap_mb: int = Query(BROADCAST_CAP_MB, ge=1, le=100_000),
    per_node_memory_gb: float = Query(MEMORY_LIMIT_GB, ge=0.05, le=512),
) -> JoinsResponse:
    """DCI-398, opt-in: which join order and distribution the planner picks."""
    return leveled(joins_answer(returns_stats, broadcast_cap_mb, per_node_memory_gb), level)


# DCI-304, opt-in: the same query after the CSV table is rewritten once.
from .rewrite import REWRITE_RESPONSE, RewriteResponse  # noqa: E402


@app.get("/api/rewrite", response_model=RewriteResponse)
def get_rewrite(level: int = Level) -> RewriteResponse:
    """The counterfactual trace, its ledger and map, and the rewrite's payback.

    No parameters: the page switches between this answer and ``/api/query``,
    so a hosted copy with no backend shows both."""
    return leveled(REWRITE_RESPONSE, level)
