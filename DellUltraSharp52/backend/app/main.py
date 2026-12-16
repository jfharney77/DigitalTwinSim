"""FastAPI app: serves the U5226KW desk map, the desk trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DESK_INTRO, DESK_INTRO_TITLE
from .anatomy32 import ANATOMY_32, DESK_INTRO_32, DESK_INTRO_TITLE_32
from .catalog import CATALOG
from .engine import (
    DP14_HBR3_GBPS,
    layout_table,
    raw_gbps,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DeskAnatomy,
    DeskResponse,
    MonitorFigure,
    MonitorInfo,
    PowerPart,
    UseCase,
    ViewingResponse,
)
from .monitors import DEFAULT_MONITOR, MONITORS, U3225QE, U3225QE_SOURCES, power_split
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viewing import DEFAULT_DISTANCE_MM, MAX_DISTANCE_MM, MIN_DISTANCE_MM, viewing
from .viz import VIZ

app = make_app(
    title="Dell UltraSharp 52 Thunderbolt Hub Monitor Inside",
    frontend_port=5262,
)


MonitorId = Query(DEFAULT_MONITOR, description="which desk: see /api/monitors")


def _monitor(monitor_id: str):
    if monitor_id not in MONITORS:
        raise HTTPException(status_code=404, detail=f"unknown monitor {monitor_id!r}")
    return MONITORS[monitor_id]


@app.get("/api/anatomy", response_model=DeskAnatomy)
def get_anatomy(level: int = Level, monitor: str = MonitorId) -> DeskAnatomy:
    small = _monitor(monitor) is U3225QE
    return leveled(ANATOMY_32 if small else ANATOMY, level)


@app.get("/api/desk", response_model=DeskResponse)
def get_desk(level: int = Level, monitor: str = MonitorId) -> DeskResponse:
    m = _monitor(monitor)
    small = m is U3225QE
    return leveled(
        DeskResponse(
            trace=simulate(m.id),
            viz=VIZ,
            panel_width_px=m.width_px,
            panel_height_px=m.height_px,
            panel_pixels=m.pixels,
            refresh_hz=m.refresh_hz,
            pd_watts=m.pd_up_w,
            max_wall_watts=m.max_w,
            layouts=layout_table(m.id),
            intro_title=DESK_INTRO_TITLE_32 if small else DESK_INTRO_TITLE,
            intro=DESK_INTRO_32 if small else DESK_INTRO,
        ),
        level,
    )


@app.get("/api/monitors", response_model=list[MonitorInfo])
def get_monitors() -> list[MonitorInfo]:
    """The two desks side by side: figures, the power split and, for the
    U3225QE, where each figure was read."""
    return [
        MonitorInfo(
            id=m.id,
            name=m.name,
            short=m.short,
            diagonal_inches=m.diagonal_inches,
            width_px=m.width_px,
            height_px=m.height_px,
            refresh_hz=m.refresh_hz,
            operating_watts=m.operating_w,
            max_watts=m.max_w,
            standby_watts=m.standby_w,
            pd_up_watts=m.pd_up_w,
            pd_down_watts=m.pd_down_w,
            watts_per_megapixel=m.watts_per_megapixel,
            max_over_typical=m.max_over_typical,
            max_less_passed_on_watts=round(m.max_w - m.pd_up_w - m.pd_down_w, 1),
            power_split=[PowerPart(id=i, label=l, watts=w) for i, l, w in power_split(m)],
            active_gbps_full_panel=raw_gbps(m.width_px, m.height_px),
            dp14_gbps=DP14_HBR3_GBPS,
            figures=[
                MonitorFigure(field=f, says=says, source=source, url=url)
                for f, (says, source, url) in U3225QE_SOURCES.items()
            ]
            if m is U3225QE
            else [],
        )
        for m in MONITORS.values()
    ]


@app.get("/api/viewing", response_model=ViewingResponse)
def get_viewing(
    level: int = Level,
    monitor: str = MonitorId,
    distance_mm: int = Query(DEFAULT_DISTANCE_MM, ge=MIN_DISTANCE_MM, le=MAX_DISTANCE_MM),
) -> ViewingResponse:
    """The panel from the seat: apparent character size per region."""
    m = _monitor(monitor)
    return leveled(ViewingResponse(**viewing(m.id, distance_mm)), level)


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
