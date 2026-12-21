"""FastAPI app: the Pro Tower's anatomy, build trace, catalog, use cases and
tour. Static data and a pure engine; no state."""

from __future__ import annotations

from typing import Literal

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, intro
from .budget import DEFAULT_CARD, DEFAULT_CPU, DEFAULT_SUPPLY
from .catalog import CATALOG
from .engine import (
    curve,
    matrix,
    order_echo,
    parts,
    region_overrides,
    simulate,
    verdict_model,
)
from .leveling import leveled, leveled_all
from .models import BuildResponse, CatalogCategory, TowerAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell Pro Tower Inside",
    frontend_port=5344,
)

CpuId = Literal["i3-14100", "i5-14500", "i7-14700", "ultra5-235", "ultra7-265"]
CardId = Literal["integrated", "rx-6300", "rtx-a400", "rx-7400", "rtx-5060"]
SupplyId = Literal["180", "360"]


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/build", response_model=BuildResponse)
def get_build(
    cpu: CpuId = DEFAULT_CPU,
    card: CardId = DEFAULT_CARD,
    supply: SupplyId = DEFAULT_SUPPLY,
    level: int = Level,
) -> BuildResponse:
    """One order's trace: added up, accepted or refused, then run."""
    title, body = intro(cpu, card, supply)
    return leveled(
        BuildResponse(
            trace=simulate(cpu, card, supply),
            viz=viz_for(supply),
            order=order_echo(cpu, card, supply),
            verdict=verdict_model(cpu, card, supply),
            parts=parts(cpu, card),
            matrix=matrix(cpu, card),
            curve=curve(),
            regions=region_overrides(cpu, card, supply),
            intro_title=title,
            intro=body,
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
    return leveled(TOUR_RESPONSE, level)
