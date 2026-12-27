"""Dell's five acoustical categories for PowerEdge servers, one copy for the
tower twins (DCI-197; first transcribed for the T560, DCI-120).

Source: Dell PowerEdge T360 Technical Guide, Rev. A03, April 2024, Tables 19
to 23, which state the categories as Dell's general scheme. The limits are
A-weighted sound power (LwA,m, bels) at 23 +/- 2 °C ambient, idle and
operating. A figure meets a category when it is at or under both limits;
placing a configuration in a category this way is arithmetic on Dell's
tables, not a statement Dell makes about that configuration.

Pure data and two pure functions.
"""

from __future__ import annotations

from typing import NamedTuple


class AcousticCategory(NamedTuple):
    category: int
    name: str
    idle_max_bels: float
    operating_max_bels: float


CATEGORY_LIMITS: tuple[AcousticCategory, ...] = (
    AcousticCategory(1, "Table-top in Office Environment", 4.7, 5.0),
    AcousticCategory(2, "Floor-standing in Office Environment", 5.1, 5.4),
    AcousticCategory(3, "General Use Space", 5.5, 5.8),
    AcousticCategory(4, "Attended Data Center", 6.9, 7.1),
    AcousticCategory(5, "Unattended Data Center", 7.5, 7.7),
)

#: Returned when a figure is louder than category 5 allows.
BEYOND_CATEGORIES = 6


def category_for(mode: str, bels: float) -> int:
    """The quietest category whose limit for this test mode the figure meets."""
    for limit in CATEGORY_LIMITS:
        ceiling = limit.idle_max_bels if mode == "idle" else limit.operating_max_bels
        if bels <= ceiling:
            return limit.category
    return BEYOND_CATEGORIES


def category_for_pair(idle_bels: float, operating_bels: float) -> int:
    """A configuration's category: it has to meet both limits."""
    return max(category_for("idle", idle_bels), category_for("operating", operating_bels))


# --- how close a figure sits to a line (TI-118) ------------------------------
#
# Dell prints K v beside each declared mean (T360 guide, Table 25: 0.4 B).
# ISO 9296:2017, 3.3.6, calls it the statistical adder for verification and
# says in Note 3 that it is not an uncertainty: it is a positive adder only.
# Mean plus K v is the statistical upper limit, L WA,c, the level below which
# 93.5 % of a batch's levels are expected to lie (3.2.8). So the spread this
# file draws goes upward from the declared figure and never downward.


class ModeMargin(NamedTuple):
    #: Bels left under the ceiling of the build's assigned category.
    under_ceiling: float
    #: Bels over the next quieter category's ceiling (negative when this mode
    #: would meet it); None for category 1, which has no quieter one.
    over_quieter: float | None


class Margins(NamedTuple):
    category: int
    idle: ModeMargin
    operating: ModeMargin
    #: True when either mode sits within ``near_bels`` of one of those lines.
    near: bool


def margins(idle_bels: float, operating_bels: float, near_bels: float = 0.4) -> Margins:
    """Each mode's distance to the lines around the build's category.

    Above category 5 there is no ceiling of its own, so ``under_ceiling`` is
    measured against category 5 and is negative.
    """
    category = category_for_pair(idle_bels, operating_bels)
    own = CATEGORY_LIMITS[min(category, len(CATEGORY_LIMITS)) - 1]
    quieter = CATEGORY_LIMITS[category - 2] if category > 1 else None

    def mode(bels: float, ceiling: float, below: float | None) -> ModeMargin:
        return ModeMargin(
            round(ceiling - bels, 2),
            None if below is None else round(bels - below, 2),
        )

    idle = mode(idle_bels, own.idle_max_bels, quieter and quieter.idle_max_bels)
    operating = mode(operating_bels, own.operating_max_bels, quieter and quieter.operating_max_bels)
    near = any(
        abs(distance) <= near_bels
        for m in (idle, operating)
        for distance in m
        if distance is not None
    )
    return Margins(category, idle, operating, near)


def upper_limit_category(idle_bels: float, operating_bels: float, kv_bels: float) -> int:
    """The category of the statistical upper limits, mean plus K v, per mode."""
    return category_for_pair(round(idle_bels + kv_bels, 2), round(operating_bels + kv_bels, 2))
