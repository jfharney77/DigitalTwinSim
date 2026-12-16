"""How many power shelves ride through a failure (TI-080). Pure arithmetic.

Inputs: the load, one shelf's rating, the supplies in a shelf, the number of
shelves, how many of them sit on feed A (the rest are on B), and what is lost.
Outputs: usable watts, shortfall and the share of the load that would have to
be shed. Same purity rule as ``engine.py``: no FastAPI, no IO, no timers.

Where the numbers come from:

* 33 kW a shelf, six 5,500 W supplies: Dell's XE9712 spec sheet (anatomy.py).
* The load: the peak of this twin's own nominal power-on trace (illustrative).
* Eight shelves: NVIDIA's count for its DGX GB200 NVL72 rack. Dell's count
  for its IR9048 build was not found, so the default is an assumption.
* NVIDIA's DGX SuperPOD reference architecture calls the shelf's six supplies
  "N redundancy": 6 x 5,500 W is the whole 33 kW, so no spare is inside it.

Assumed, and not confirmed for any vendor's rack: a shelf takes one feed, and
the surviving shelves share the busbar ideally with no overload rating. How
the rack sheds load (GPU power caps, dropping trays) is not modelled.
"""

from __future__ import annotations

from .engine import simulate
from .leveling import L
from .models import (
    FeedConfig,
    FeedMinimum,
    FeedResult,
    FeedsResponse,
    SourceLink,
)

LOAD_WATTS = max(s.power_watts for s in simulate())
SHELF_WATTS = 33_000
SUPPLIES_PER_SHELF = 6
DEFAULT_SHELVES = 8
# The panel offers 1..GRID_SHELVES shelves and every split of each.
GRID_SHELVES = 10
FAILURES = ("none", "supply", "shelf", "feed")

_SEARCH_CEILING = 100_000


def even_split(shelves: int) -> int:
    """Shelves on feed A when they are dealt out as evenly as they can be."""
    return (shelves + 1) // 2


def evaluate(
    failure: str,
    *,
    shelves: int = DEFAULT_SHELVES,
    split_a: int | None = None,
    load_watts: int = LOAD_WATTS,
    shelf_watts: int = SHELF_WATTS,
    supplies_per_shelf: int = SUPPLIES_PER_SHELF,
) -> FeedResult:
    """What is left after one failure. "feed" loses whichever feed carries
    more shelves (A on a tie), so an uneven split reports the worse case."""
    split_a = even_split(shelves) if split_a is None else split_a
    if failure not in FAILURES:
        raise ValueError(f"unknown failure {failure!r}")
    if shelves < 1 or load_watts <= 0 or shelf_watts <= 0 or supplies_per_shelf < 1:
        raise ValueError("shelves, load, shelf rating and supplies must be positive")
    if not 0 <= split_a <= shelves:
        raise ValueError("feed A cannot carry more shelves than the rack has")
    total = shelves * shelf_watts
    lost_feed = None
    if failure == "supply":
        usable = total - round(shelf_watts / supplies_per_shelf)
    elif failure == "shelf":
        usable = total - shelf_watts
    elif failure == "feed":
        split_b = shelves - split_a
        lost_feed = "A" if split_a >= split_b else "B"
        usable = total - max(split_a, split_b) * shelf_watts
    else:
        usable = total
    shortfall = max(0, load_watts - usable)
    return FeedResult(
        failure=failure,
        usable_watts=usable,
        shortfall_watts=shortfall,
        shed_share=shortfall / load_watts,
        lost_feed=lost_feed,
    )


def minimum_shelves(
    failure: str,
    *,
    load_watts: int = LOAD_WATTS,
    shelf_watts: int = SHELF_WATTS,
    supplies_per_shelf: int = SUPPLIES_PER_SHELF,
) -> int:
    """Fewest shelves, split evenly between the feeds, that shed nothing."""
    for n in range(1, _SEARCH_CEILING):
        result = evaluate(
            failure,
            shelves=n,
            load_watts=load_watts,
            shelf_watts=shelf_watts,
            supplies_per_shelf=supplies_per_shelf,
        )
        if result.shortfall_watts == 0:
            return n
    raise ValueError("no shelf count carries that load")


INTRO = L(
    standard=(
        "A lost feed takes every shelf on it, so riding through one takes "
        "about twice the shelves that carrying the load does. Pick a shelf "
        "count, a split between the two feeds and a failure."
    ),
    novice=(
        "A power shelf is a drawer that turns the building's electricity into "
        "the kind the rack uses. The building supplies the rack through two "
        "separate power lines, called feeds, named A and B here. If a whole "
        "feed fails, every shelf plugged into it stops. So to keep running "
        "without it you need about twice as many shelves as the work itself "
        "needs. Try it: choose how many shelves there are, how many are on "
        "feed A, and what breaks."
    ),
    expert=(
        "Feed loss removes every shelf on that feed: ride-through costs about "
        "2N shelves. Set count, A/B split and failure."
    ),
)

ASSUMPTIONS = [
    L(
        standard=(
            "Assumed: each shelf takes one feed. A shelf that could draw from "
            "both would change the feed row."
        ),
        novice=(
            "This panel assumes each shelf is plugged into only one of the two "
            "feeds. That is not confirmed. A shelf that could use both would "
            "change the answer for a lost feed."
        ),
        expert="Assumption: single-feed shelves. Dual-input shelves change the feed row.",
    ),
    L(
        standard=(
            "Eight shelves is NVIDIA's count for its DGX GB200 rack, which it "
            "calls N+N. Dell's shelf count for the XE9712's rack was not "
            "found. The load is this twin's illustrative peak."
        ),
        novice=(
            "The starting figure of eight shelves comes from NVIDIA's own "
            "version of this rack. We did not find the number Dell fits. The "
            "amount of power the rack draws here is this model's example "
            "figure, not a measurement."
        ),
        expert="8 shelves = NVIDIA DGX GB200 (N+N); Dell's count not found. Load is illustrative.",
    ),
    L(
        standard=(
            "Not modelled: how the rack sheds a shortfall (GPU power caps, "
            "dropping trays), and any short overload a shelf could ride."
        ),
        novice=(
            "This panel only says how much power is missing. It does not show "
            "what the rack then does about it, such as slowing the graphics "
            "chips or switching trays off."
        ),
        expert="Shedding mechanism (power caps, tray drop) and shelf overload ratings not modelled.",
    ),
]

SOURCES = [
    SourceLink(
        label="NVIDIA DGX GB200 user guide: hardware (eight 33 kW power shelves of six 5.5 kW supplies, N+N redundancy, about 120 kW a rack)",
        url="https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html",
    ),
    SourceLink(
        label="NVIDIA DGX SuperPOD GB200 reference architecture: components (the shelf's six supplies are configured as N redundancy, up to 33 kW)",
        url="https://docs.nvidia.com/dgx-superpod/reference-architecture-scalable-infrastructure-gb200/latest/dgx-superpod-components.html",
    ),
]


def feeds(
    *,
    shelves: int = DEFAULT_SHELVES,
    split_a: int | None = None,
    failure: str = "none",
    load_watts: int = LOAD_WATTS,
    shelf_watts: int = SHELF_WATTS,
    supplies_per_shelf: int = SUPPLIES_PER_SHELF,
) -> FeedsResponse:
    """The requested rack, the minimum table, and every shelf count and split
    the panel can pick (so a static build answers the panel from one file)."""
    split_a = even_split(shelves) if split_a is None else split_a
    rating = dict(
        load_watts=load_watts,
        shelf_watts=shelf_watts,
        supplies_per_shelf=supplies_per_shelf,
    )

    def config(n: int, a: int) -> FeedConfig:
        return FeedConfig(
            shelves=n,
            split_a=a,
            results=[evaluate(f, shelves=n, split_a=a, **rating) for f in FAILURES],
        )

    return FeedsResponse(
        load_watts=load_watts,
        shelf_watts=shelf_watts,
        supplies_per_shelf=supplies_per_shelf,
        shelves=shelves,
        split_a=split_a,
        result=evaluate(failure, shelves=shelves, split_a=split_a, **rating),
        minimums=[
            FeedMinimum(failure=f, shelves=minimum_shelves(f, **rating))
            for f in FAILURES
        ],
        grid=[config(n, a) for n in range(1, GRID_SHELVES + 1) for a in range(n + 1)],
        intro=INTRO,
        assumptions=ASSUMPTIONS,
        sources=SOURCES,
    )
