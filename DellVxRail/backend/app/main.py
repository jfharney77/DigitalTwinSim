"""FastAPI app: serves the VxRail cluster anatomy, first-run trace, catalog,
and use cases. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMIES
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClusterAnatomy,
    FirstRunResponse,
    Scenario,
    UpgradeRequest,
    UpgradeResponse,
    UseCase,
)
from . import maintenance, twonode
from .upgrade import upgrade
from .nodeadd import SCENARIOS as NODE_ADD_SCENARIOS, simulate_node_add
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import TWO_NODE_VIZ, VIZ

app = make_app(
    title="VxRail Inside",
    frontend_port=5179,
)


# Scenario id -> the pure function that produces its trace. ``first-run`` is
# the default, so every existing caller of /api/firstrun and /api/anatomy
# gets exactly what it got before scenarios existed.
DEFAULT_SCENARIO = "first-run"
TRACES = {
    DEFAULT_SCENARIO: simulate,
    "node-add-mismatch": simulate_node_add,
    **maintenance.TRACES,
    **twonode.TRACES,
}

# Listed in the order they were added; the earlier entries are unchanged.
SCENARIOS = [*NODE_ADD_SCENARIOS, *maintenance.SCENARIOS, *twonode.SCENARIOS]

ScenarioParam = Query(
    DEFAULT_SCENARIO,
    description=(
        "Which trace: first-run (default), node-add-mismatch, maintenance, "
        "too-full, maintenance-six-hosts, two-node or two-node-node-first."
    ),
)


def _known(scenario: str) -> str:
    if scenario not in TRACES:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return scenario


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level, scenario: str = ScenarioParam) -> ClusterAnatomy:
    # The node-add scenario is drawn on a taller copy of the map with a fifth
    # node and the six-host maintenance scenario on one with six; the default
    # is the four-node map, unchanged.
    return leveled(ANATOMIES[_known(scenario)], level)


# exclude_none keeps the first-run response byte-identical: the scenario-only
# fields on FirstRunState are None there and never reach the wire.
# (One line on purpose: scripts/gen_components.py finds the trace route by
# scanning for `@app.get("/api/...", response_model=...Response`.)
@app.get("/api/firstrun", response_model=FirstRunResponse, response_model_exclude_none=True)
def get_firstrun(level: int = Level, scenario: str = ScenarioParam) -> dict:
    # Returned as the already-dumped dict (None fields dropped) so the static
    # snapshot builder, which calls this function directly, writes exactly what
    # FastAPI's response_model_exclude_none path serves. See docs/STATIC_HOSTING.md.
    trace = TRACES[_known(scenario)]()
    viz = TWO_NODE_VIZ if scenario in twonode.TRACES else VIZ
    return leveled(FirstRunResponse(trace=trace, viz=viz), level).model_dump(
        mode="json", by_alias=True, exclude_none=True
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/drainline")
def get_drainline(level: int = Level) -> dict:
    """The drain-line table the maintenance scenarios are read against: how
    full a vSAN ESA RAID-5 datastore may be for one host to leave with its
    data, by host count. Numbers only, computed by ``maintenance.drain_line``;
    ``level`` is accepted like every other route and changes nothing."""
    return {
        "policy": maintenance.POLICY,
        "relayoutHours": maintenance.ADAPTIVE_RELAYOUT_H,
        "rows": maintenance.drain_table(),
    }


@app.get("/api/twonode")
def get_twonode(level: int = Level) -> dict:
    """The eight up/down combinations of node A, node B and the witness, before
    vSAN recounts any votes, computed by ``twonode.available``. Numbers only."""
    return {"rows": twonode.truth_table()}


# Where a rolling upgrade's hours go (DCI-285). One GET: the page fetches the
# defaults once and moves its sliders with the same arithmetic in the browser
# (frontend/src/upgrade.ts, pinned to this model by a fixture), so the hosted
# site needs nothing but the snapshot.
@app.get("/api/upgrade", response_model=UpgradeResponse)
def get_upgrade(
    level: int = Level,
    hosts: int = Query(4, ge=3, le=64),
    ram: int = Query(512, ge=64, le=4096),
    link: int = Query(25, ge=1, le=400),
    dirty: float = Query(0.5, ge=0.0, le=20.0),
    reboot: int = Query(15, ge=1, le=240),
) -> UpgradeResponse:
    request = UpgradeRequest(hosts=hosts, ram=ram, link=link, dirty=dirty, reboot=reboot)
    return leveled(upgrade(request), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
