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
