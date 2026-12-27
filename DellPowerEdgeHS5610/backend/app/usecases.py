"""Two ways an HS5610 gets bought, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Both are representative scenarios, not Dell customer accounts. The hot-aisle
counts come from the engine; the repair rate is illustrative.
"""

from __future__ import annotations

from .engine import simulate
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_END = simulate()[-1]
#: Walks into the hot aisle one further DIMM-style repair adds, per build:
#: the service steps' entries (the story's total minus the first day's).
_FIRST_DAY = simulate()[1]
REAR_PER_REPAIR = _END.rear.hot_aisle_entries - _FIRST_DAY.rear.hot_aisle_entries
COLD_PER_REPAIR = _END.cold.hot_aisle_entries - _FIRST_DAY.cold.hot_aisle_entries
#: Illustrative: repairs a year across the fleet in the first use case.
REPAIRS_A_YEAR = 200

USE_CASES: list[UseCase] = [
    UseCase(
        id="warm-hot-aisle-fleet",
        title="A cloud fleet with contained, warm hot aisles",
        summary=(
            "An operator runs contained hot aisles warm to save cooling "
            "energy, and wants nobody working in them."
        ),
        narrative=[
            L(
                novice=(
                    "This operator closes off the aisles behind its racks and "
                    "lets them run hot, because that saves energy on "
                    "cooling. The price is that working back there is "
                    "uncomfortable and slow, so it wants repairs done from "
                    "the front."
                ),
                standard=(
                    "Contained hot aisles run warm to cut cooling energy. "
                    "Every walk in costs time and means working in exhaust "
                    "air, so the operator orders the cold-aisle-service "
                    "build on blind-mate rails."
                ),
                expert="Contained warm hot aisle; cold-aisle service build to keep staff out.",
            ),
            L(
                novice=(
                    f"At an example {REPAIRS_A_YEAR} memory-style repairs a "
                    f"year, the ordinary build would send people round the "
                    f"back {REAR_PER_REPAIR * REPAIRS_A_YEAR} times. The "
                    f"cold-aisle build sends them {COLD_PER_REPAIR * REPAIRS_A_YEAR} "
                    f"times; only the first day of each server needs the trip."
                ),
                standard=(
                    f"At an illustrative {REPAIRS_A_YEAR} repairs a year like "
                    f"the twin's, the rear-I/O build costs "
                    f"{REAR_PER_REPAIR * REPAIRS_A_YEAR} hot-aisle entries and "
                    f"the cold-aisle build {COLD_PER_REPAIR * REPAIRS_A_YEAR}; "
                    f"each new server still costs one, Dell's install step 3."
                ),
                expert=(
                    f"{REPAIRS_A_YEAR} repairs/yr: {REAR_PER_REPAIR * REPAIRS_A_YEAR} vs "
                    f"{COLD_PER_REPAIR * REPAIRS_A_YEAR} entries; +1 per new server."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="service-build", option_id="cold-aisle", qty=1,
                        rationale="Service from the front; no cable arm, since the rails take none."),
            UseCaseItem(category_id="management", option_id="osm", qty=1,
                        rationale="Illustrative: an operator already running OpenBMC across its fleet."),
            UseCaseItem(category_id="power", option_id="psu-1100-lvdc", qty=2,
                        rationale="Illustrative: a DC-powered row."),
        ],
        outcomes=[
            Stat(label="Hot-aisle entries per repair", value=f"{COLD_PER_REPAIR}"),
            Stat(label="Entries per new server", value="1 (Dell's step 3)"),
        ],
    ),
    UseCase(
        id="colo-cage",
        title="A few servers in a colocation cage",
        summary=(
            "A small cage where the rear is a step away and a cable arm is "
            "wanted. The ordinary build is the right one."
        ),
        narrative=[
            L(
                novice=(
                    "A company rents a small fenced area in someone else's "
                    "data centre. The back of its racks is a couple of steps "
                    "away, and it likes cable arms that let a server slide "
                    "out without unplugging anything. The special rails "
                    "cannot take a cable arm, so the ordinary build suits it."
                ),
                standard=(
                    "A colocation cage with open rear access. The operator "
                    "wants cable management arms; Dell's blind-mate rails "
                    "are not compatible with CMAs, so it orders the rear-I/O "
                    "build."
                ),
                expert="Colo cage, CMAs wanted -> rear-I/O build (blind-mate rails refuse CMAs).",
            ),
            L(
                novice=(
                    f"Each memory repair costs {REAR_PER_REPAIR} trips round "
                    f"the back in the twin's procedure. Here that is a few "
                    f"steps, not a hot corridor."
                ),
                standard=(
                    f"Each repair like the twin's costs {REAR_PER_REPAIR} "
                    f"hot-aisle entries; in an uncontained cage that matters "
                    f"less."
                ),
                expert=f"{REAR_PER_REPAIR} entries per repair; acceptable without containment.",
            ),
        ],
        config=[
            UseCaseItem(category_id="service-build", option_id="rear-io", qty=1,
                        rationale="Keeps the option of a cable management arm."),
            UseCaseItem(category_id="management", option_id="idrac9", qty=1,
                        rationale="Illustrative: the operator's tools already speak iDRAC."),
            UseCaseItem(category_id="power", option_id="psu-700", qty=2,
                        rationale="Illustrative: a light build."),
        ],
        outcomes=[
            Stat(label="Hot-aisle entries per repair", value=f"{REAR_PER_REPAIR}"),
        ],
    ),
]
