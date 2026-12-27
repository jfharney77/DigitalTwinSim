"""FastAPI app: serves the SD25TB5 dock map, the plug-in trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DOCK_INTRO, DOCK_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    ADAPTER_RATING_W,
    DOWNSTREAM_BUDGET_W,
    host_contracts,
    simulate,
)
from .docks import DSC_RATIO, WD25, stream_budget_gbps
from .drive import drive_budget
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DockAnatomy,
    DockModel,
    DockResponse,
    DriveBudget,
    UseCase,
    Wd25Response,
)
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES
from .viz import WD25_VIZ
from .wd25 import WD25_NOTES, fit_rows, simulate_wd25
from .wd25 import host_contracts as wd25_contracts
from .wd25_extras import WD25_ANATOMY, WD25_CATALOG, WD25_INTRO, WD25_INTRO_TITLE

app = make_app(
    title="Dell Pro Thunderbolt 5 Smart Dock Inside",
    frontend_port=5233,
)


def _is_wd25(model: str) -> bool:
    """``?model=``: the Thunderbolt dock by default, or its USB-C sibling."""
    if model not in ("sd25tb5", "wd25"):
        raise HTTPException(status_code=404, detail=f"unknown dock model {model!r}")
    return model == "wd25"


@app.get("/api/anatomy", response_model=DockAnatomy)
def get_anatomy(level: int = Level, model: DockModel = "sd25tb5") -> DockAnatomy:
    return leveled(WD25_ANATOMY if _is_wd25(model) else ANATOMY, level)


# No response_model: the two docks answer with different models, and each is
# serialised by alias as it is, so the default answer is unchanged.
@app.get("/api/dock", response_model=None)
def get_dock(level: int = Level, model: DockModel = "sd25tb5") -> DockResponse:
    if _is_wd25(model):
        return leveled(
            Wd25Response(
                trace=simulate_wd25(),
                viz=WD25_VIZ,
                adapter_rating_watts=WD25.adapter_w,
                downstream_budget_watts=WD25.downstream_budget_w,
                contracts=wd25_contracts(),
                intro_title=WD25_INTRO_TITLE,
                intro=WD25_INTRO,
                modes=fit_rows(),
                stream_budget_gbps=round(stream_budget_gbps(WD25.dp_lanes), 3),
                dsc_ratio=DSC_RATIO,
                notes=WD25_NOTES,
            ),
            level,
        )
    return leveled(
        DockResponse(
            trace=simulate(),
            viz=VIZ,
            adapter_rating_watts=ADAPTER_RATING_W,
            downstream_budget_watts=DOWNSTREAM_BUDGET_W,
            contracts=host_contracts(),
            intro_title=DOCK_INTRO_TITLE,
            intro=DOCK_INTRO,
        ),
        level,
    )


@app.get("/api/drive-budget", response_model=DriveBudget)
def get_drive_budget(level: int = Level) -> DriveBudget:
    """What the Thunderbolt dock's link leaves for an external drive (TI-025).
    A route of its own, so the plug-in trace's answer does not change."""
    return leveled(drive_budget(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level, model: DockModel = "sd25tb5") -> list[CatalogCategory]:
    return leveled_all(WD25_CATALOG if _is_wd25(model) else CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)
