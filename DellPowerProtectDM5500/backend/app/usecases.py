"""Use-case build sheets for the DM5500 twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Hardware and licences come from ``app.capacity``;
the sites and their terabytes are illustrative, not named customers."""

from __future__ import annotations

from .capacity import (
    BASE_USABLE_TB,
    CACHE_RULE_TB,
    EXPANSION_HDDS,
    LICENCE_STEP_TB,
    SERVER_HDD_TB,
    hardware_for,
    raw_tb,
    rung_for,
    steps_between,
)
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

#: Illustrative needs, in TB of stored backups after deduplication.
_SMALL_NEED, _GROW_NEED, _LARGE_NEED = 20, 30, 245
_SMALL, _GROW, _LARGE = (rung_for(n) for n in (_SMALL_NEED, _GROW_NEED, _LARGE_NEED))

USE_CASES: list[UseCase] = [
    UseCase(
        id="past-24",
        title="Six terabytes over the line",
        summary=(
            f"A site needs {_GROW_NEED} TB on an appliance that stops at {BASE_USABLE_TB}. The smallest "
            "upgrade Dell describes is an SSD, ten drives and a licence."
        ),
        narrative=[
            L(
                novice=(
                    f"The box is full at {BASE_USABLE_TB} TB and the site "
                    f"needs {_GROW_NEED}. That is only a little more, but the "
                    f"parts do not come in little amounts. A second fast "
                    f"drive has to go into slot 3 first. Then ten hard "
                    f"drives, because the box is described with either eight "
                    f"or eighteen of them. Then one licence step."
                ),
                standard=(
                    f"{_GROW_NEED} TB rounds up to the {_GROW} TB licence, "
                    f"one step of {LICENCE_STEP_TB}. The hardware under it "
                    f"cannot be bought in that size: passing {CACHE_RULE_TB} "
                    f"TB needs the 3.84 TB cache SSD, and the next server "
                    f"build Dell describes has {EXPANSION_HDDS} more customer "
                    f"drives. {EXPANSION_HDDS * SERVER_HDD_TB} TB of disk goes "
                    f"in so that {LICENCE_STEP_TB} TB can be licensed."
                ),
                expert=(
                    f"{_GROW_NEED} TB -> rung {_GROW}: slot 3 SSD, "
                    f"+{EXPANSION_HDDS} HDD, +{LICENCE_STEP_TB} TB licence."
                ),
            ),
            (
                "The same hardware then carries five more licence steps with no "
                "further parts, so the cost of crossing the line is paid once. The "
                "planner on the trace page shows the same jump for any size."
            ),
        ],
        config=[
            UseCaseItem(category_id="cache", option_id="cache-slot-3-ssd", qty=1,
                        rationale="Required before the 25th terabyte."),
            UseCaseItem(category_id="server-build", option_id="server-96", qty=1,
                        rationale="Ten more 12 TB drives turn the smaller build into this one."),
            UseCaseItem(category_id="licence", option_id="licence-step",
                        qty=len(steps_between(BASE_USABLE_TB, _GROW)),
                        rationale=f"{BASE_USABLE_TB} to {_GROW} TB."),
        ],
        outcomes=[
            Stat(label="Needed (example)", value=f"{_GROW_NEED} TB"),
            Stat(label="Licensed", value=f"{_GROW} TB"),
            Stat(label="Drives fitted", value=f"{raw_tb(hardware_for(_GROW))} TB"),
        ],
    ),
    UseCase(
        id="small-site",
        title="A small site that stays small",
        summary=f"{_SMALL_NEED} TB of backups on the smaller server, where a licence step needs no parts.",
        narrative=[
            L(
                novice=(
                    f"A branch office keeps {_SMALL_NEED} TB of backups. One "
                    f"box does everything: the backup program, the storage "
                    f"and one set of web pages for both. The licence is "
                    f"{_SMALL} TB, the most this build allows, and slot 3 "
                    f"keeps its blank cover."
                ),
                standard=(
                    f"{_SMALL_NEED} TB rounds up to the {_SMALL} TB licence on "
                    f"the {BASE_USABLE_TB} TB server. Licensed equals allowed, "
                    f"so there is no room to grow by licence alone; the next "
                    f"step needs the slot 3 SSD and ten drives."
                ),
                expert=f"{_SMALL_NEED} TB -> rung {_SMALL}, base build, no headroom.",
            ),
            (
                "The permanent licence has to be loaded within 90 days, because the "
                "default one that ships with the appliance covers 12 TB and expires."
            ),
        ],
        config=[
            UseCaseItem(category_id="server-build", option_id="server-24", qty=1,
                        rationale=f"{BASE_USABLE_TB} TB covers the need."),
            UseCaseItem(category_id="licence", option_id="licence-step",
                        qty=len(steps_between(0, _SMALL)),
                        rationale=f"Two steps of {LICENCE_STEP_TB} TB."),
        ],
        outcomes=[
            Stat(label="Needed (example)", value=f"{_SMALL_NEED} TB"),
            Stat(label="Licensed", value=f"{_SMALL} TB"),
            Stat(label="Drives fitted", value=f"{raw_tb(hardware_for(_SMALL))} TB"),
        ],
    ),
    UseCase(
        id="top-of-range",
        title="Five terabytes past 240",
        summary=f"A need of {_LARGE_NEED} TB lands on the one licence step that is not {LICENCE_STEP_TB}.",
        narrative=[
            L(
                novice=(
                    f"A larger site needs {_LARGE_NEED} TB. Counting in "
                    f"twelves, the next size after 240 would be 252. That "
                    f"size does not exist. The only one left is {_LARGE}, so "
                    f"the last step is bigger than the others."
                ),
                standard=(
                    f"{_LARGE_NEED} TB is above the 240 TB licence, and the "
                    f"next is {_LARGE}, 16 TB on. It needs all three "
                    f"enclosures and {raw_tb(hardware_for(_LARGE))} TB of "
                    f"drives. Beyond {_LARGE} there is no larger DM5500, so a "
                    f"site this close to the top should plan for a second "
                    f"system."
                ),
                expert=f"{_LARGE_NEED} TB -> rung {_LARGE} (+16), 3 enclosures, no headroom.",
            ),
            (
                "Nothing in this build can grow further by parts or by licence. Older "
                "copies can move to the Cloud Tier, which Dell gives as 2:1."
            ),
        ],
        config=[
            UseCaseItem(category_id="server-build", option_id="server-96", qty=1,
                        rationale="Enclosures attach only to the full server."),
            UseCaseItem(category_id="cache", option_id="cache-slot-3-ssd", qty=1,
                        rationale="Required above 24 TB."),
            UseCaseItem(category_id="enclosures", option_id="enclosures-3", qty=1,
                        rationale="The only configuration above 192 TB."),
            UseCaseItem(category_id="licence", option_id="licence-step",
                        qty=len(steps_between(0, _LARGE)),
                        rationale="Twenty steps of 12 TB and one of 16."),
            UseCaseItem(category_id="cloud", option_id="cloud-tier-2-to-1", qty=1,
                        rationale="Room for old copies once the box is full."),
        ],
        outcomes=[
            Stat(label="Needed (example)", value=f"{_LARGE_NEED} TB"),
            Stat(label="Licensed", value=f"{_LARGE} TB"),
            Stat(label="Drives fitted", value=f"{raw_tb(hardware_for(_LARGE))} TB"),
        ],
    ),
]
