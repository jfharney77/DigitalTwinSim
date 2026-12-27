"""FastAPI app: serves the PowerEdge XR5610 anatomy, the order trace, the
catalog, use cases and the narrated tour. All content is static data plus a
pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, OPEN_QUESTIONS, ORDER_INTRO, ORDER_INTRO_TITLE
from .catalog import CATALOG
from .engine import PART_REGIONS, simulate
from .leveling import leveled, leveled_all
from .models import (
    BuildRow,
    CatalogCategory,
    OrderResponse,
    PartLine,
    RegionLine,
    ScenarioInfo,
    ServerAnatomy,
    UseCase,
)
from .rules import (
    ALTITUDE_CASE_M,
    BUILDS,
    DEFAULT_BUILD,
    MATRICES,
    PARTS,
    SCENARIO_BUILDS,
    ceiling,
    orientation_cost,
    part_ceiling,
    site_ceiling,
)
from .scenarios import BASELINE, INTRO, INTRO_TITLE, PSU_FAIL, SCENARIO_VIZ, SCENARIOS, supply_rows
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XR5610",
    frontend_port=5301,
)


def _table(part: str, chassis: str) -> str:
    row = MATRICES[chassis].parts.get(part)
    return next(iter(row.values())).table if row else "no row in this chassis's tables"


def part_lines(build_id: str = DEFAULT_BUILD) -> list[PartLine]:
    mine = set({**BUILDS, **SCENARIO_BUILDS}[build_id].parts)
    return [
        PartLine(
            part_id=p.id, name=p.name, kind=p.kind, region_ids=PART_REGIONS[p.kind],
            front_c=part_ceiling(p.id, "front"), rear_c=part_ceiling(p.id, "rear"),
            front_table=_table(p.id, "front"), rear_table=_table(p.id, "rear"),
            in_build=p.id in mine,
        )
        for p in PARTS.values()
    ]


def region_lines(build_id: str = DEFAULT_BUILD) -> list[RegionLine]:
    """Each map region's lowest part line in each chassis, over the build."""
    out: dict[str, list[float | None]] = {}
    for line in part_lines(build_id):
        if not line.in_build:
            continue
        for rid in line.region_ids:
            got = out.setdefault(rid, [None, None])
            for i, v in enumerate((line.front_c, line.rear_c)):
                if v is not None and (got[i] is None or v < got[i]):
                    got[i] = v
    return [RegionLine(region_id=r, front_c=f, rear_c=b) for r, (f, b) in out.items()]


def build_rows(extra: tuple = ()) -> list[BuildRow]:
    rows = []
    for b in (*extra, *BUILDS.values()):
        f, r = ceiling(b.parts, "front"), ceiling(b.parts, "rear")
        rows.append(BuildRow(
            id=b.id, name=b.name, parts=list(b.parts), front_c=f.limit_c, rear_c=r.limit_c,
            orientation_cost_c=orientation_cost(b.parts), front_binding=list(f.binding_parts),
            rear_binding=list(r.binding_parts), why=b.why,
        ))
    return rows


def altitude_case() -> list[str]:
    parts = BUILDS[DEFAULT_BUILD].parts
    front = site_ceiling(parts, "front", ALTITUDE_CASE_M)
    rear_sea = site_ceiling(parts, "rear", 0)
    rear = site_ceiling(parts, "rear", ALTITUDE_CASE_M)
    return [
        f"Inference build, front accessed, at {ALTITUDE_CASE_M:,} m: 50 - ({ALTITUDE_CASE_M:,} - 900) / 80 = {front:g} °C, "
        f"the rear chassis's sea-level {rear_sea:g} °C.",
        f"The rear chassis at {ALTITUDE_CASE_M:,} m: {rear:g} °C, on the ASHRAE A3 slope of 175 m per °C "
        f"(an estimate: the XR5610 guide's A3 slope was not read).",
    ]


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/order", response_model=OrderResponse)
def get_order(level: int = Level, scenario: str = Query(BASELINE)) -> OrderResponse:
    """The default order (the inference build, front accessed, at sea level),
    or with ``?scenario=psu-fail`` the edge2 build losing a supply."""
    if scenario == PSU_FAIL:
        edge2 = SCENARIO_BUILDS["edge2"]
        return leveled(
            OrderResponse(
                build_id=edge2.id,
                build_name=edge2.name,
                trace=simulate(build_id=edge2.id, psu_state="fail"),
                viz=SCENARIO_VIZ,
                parts=part_lines(edge2.id),
                builds=build_rows((edge2,)),
                region_lines=region_lines(edge2.id),
                altitude_case=altitude_case(),
                open_questions=OPEN_QUESTIONS,
                intro_title=INTRO_TITLE,
                intro=INTRO,
                scenario=PSU_FAIL,
                supply_rows=supply_rows(),
            ),
            level,
        )
    if scenario != BASELINE:
        raise HTTPException(404, f"unknown scenario {scenario!r}")
    return leveled(
        OrderResponse(
            build_id=DEFAULT_BUILD,
            build_name=BUILDS[DEFAULT_BUILD].name,
            trace=simulate(),
            viz=VIZ,
            parts=part_lines(),
            builds=build_rows(),
            region_lines=region_lines(),
            altitude_case=altitude_case(),
            open_questions=OPEN_QUESTIONS,
            intro_title=ORDER_INTRO_TITLE,
            intro=ORDER_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
