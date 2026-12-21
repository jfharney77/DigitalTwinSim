"""Component catalog for the DM5500 twin — backend data. Categories map onto
the map's regions via ``region_ids``. Counts and limits come from
``app.capacity``, whose constants name the Dell page they were read on; each
option says which page its figures come from."""

from __future__ import annotations

from .capacity import (
    BASE,
    BASE_HDDS,
    BASE_USABLE_TB,
    CACHE_RULE_TB,
    CLOUD_PER_ACTIVE,
    DEFAULT_LICENCE_DAYS,
    DEFAULT_LICENCE_TB,
    ENCLOSURE_HDDS,
    ENCLOSURE_HDD_TB,
    EXPANSION_HDDS,
    FULL_HDDS,
    FULL_SERVER,
    LADDER,
    LICENCE_STEP_TB,
    MAX_LICENCE_TB,
    MAX_USABLE_TB,
    SERVER_HDD_TB,
    Fitted,
    cache_gb_per_tb,
    cache_tb,
    raw_tb,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_INFOHUB = "Dell InfoHub paper, read 2026-12-19"
_GUIDE = "Dell 5.15 installation guide, read 2026-12-12 and quoted"
_RAW0, _RAW1 = raw_tb(BASE), raw_tb(FULL_SERVER)
_FULL = MAX_USABLE_TB[0]


def _enclosures(n: int) -> CatalogOption:
    f = Fitted(FULL_HDDS, True, n)
    now, before = MAX_USABLE_TB[n], MAX_USABLE_TB[n - 1]
    source = _INFOHUB if n == 3 else f"{now} TB: {_GUIDE}"
    words = {1: "One enclosure", 2: "Two enclosures", 3: "Three enclosures"}[n]
    return CatalogOption(
        id=f"enclosures-{n}",
        name=words,
        summary=f"Up to {now} TB usable on {raw_tb(f)} TB of drives. {source}.",
        details=L(
            novice=(
                f"{words} of {ENCLOSURE_HDDS} hard drives each, under a "
                f"server whose own slots are all full. There are then "
                f"{raw_tb(f)} TB of disk for backups, and Dell allows {now} "
                f"TB of it to be used, {now - before} more than without the "
                f"last box."
            ),
            standard=(
                f"{raw_tb(f)} TB raw: {_RAW1} in the server and {n} x "
                f"{ENCLOSURE_HDDS * ENCLOSURE_HDD_TB} outside it. Allowance "
                f"{now} TB, {now / raw_tb(f):.2f} of raw, {now - before} TB "
                f"above the step before. The server's cache covers it at "
                f"{cache_gb_per_tb(f, now):.1f} GB a terabyte, since an "
                f"enclosure's twelve bays all hold hard drives."
            ),
            expert=f"Raw {raw_tb(f)}, allowed {now}, cache {cache_gb_per_tb(f, now):.1f} GB/TB.",
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="server-build",
        name="Server build",
        blurb=(
            "Dell describes the server with two sets of drives. The smaller one "
            "grows into the larger in place."
        ),
        limits=(
            f"24 slots. {BASE_HDDS} or {FULL_HDDS} customer drives of {SERVER_HDD_TB} TB; "
            "no count in between was found"
        ),
        region_ids=["boot", "cache-slot-2", "internal", "customer-base", "customer-expansion"],
        options=[
            CatalogOption(
                id="server-24",
                name=f"{BASE_USABLE_TB} TB server",
                summary=f"13 drives, {_RAW0} TB for backups, slot 3 empty. {_INFOHUB}.",
                details=L(
                    novice=(
                        f"The smaller build. {BASE_HDDS} drives hold backups, "
                        f"{_RAW0} TB of disk, and Dell allows "
                        f"{BASE_USABLE_TB} TB of it to be used. Eleven slots "
                        "have blank covers. Growing later does not mean a new "
                        "machine: the empty slots are there for it."
                    ),
                    standard=(
                        f"Two boot SSDs, one 1.92 TB cache SSD, two internal "
                        f"drives and {BASE_HDDS} x {SERVER_HDD_TB} TB customer "
                        f"drives. Allowance {BASE_USABLE_TB} TB, "
                        f"{BASE_USABLE_TB / _RAW0:.2f} of raw. The full server "
                        f"reaches {_FULL / _RAW1:.2f} with the same drives, so "
                        "part of the gap here is what Dell sells the build "
                        "for. Dell's paper says slots 0 to 13 are populated "
                        "and also that slot 3 is empty: 13 drives."
                    ),
                    expert=f"13 drives, raw {_RAW0}, allowed {BASE_USABLE_TB}, slot 3 filler.",
                ),
            ),
            CatalogOption(
                id="server-96",
                name=f"{_FULL} TB server",
                summary=f"All 24 slots filled, {_RAW1} TB for backups. {_INFOHUB}.",
                details=L(
                    novice=(
                        f"The larger build, with every slot in use. "
                        f"{FULL_HDDS} drives hold backups, {_RAW1} TB of "
                        f"disk, and Dell allows {_FULL} TB of it. This is "
                        "the most one box can do, and the only build that "
                        "extra boxes can be added to."
                    ),
                    standard=(
                        f"{FULL_HDDS} x {SERVER_HDD_TB} = {_RAW1} TB raw, "
                        f"allowance {_FULL} TB, and {cache_tb(FULL_SERVER):.2f} "
                        f"TB of cache across slots 2 and 3. Enclosures attach "
                        "only to this build (installation guide 5.19)."
                    ),
                    expert=f"24 drives, raw {_RAW1}, allowed {_FULL}, cache {cache_tb(FULL_SERVER):.2f} TB.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cache",
        name="Second cache SSD",
        blurb="The part that has to come before any growth, and that adds no capacity.",
        limits=f"Slot 3. Required above {CACHE_RULE_TB} TB usable",
        region_ids=["cache-slot-3"],
        options=[
            CatalogOption(
                id="cache-slot-3-ssd",
                name="3.84 TB SSD in slot 3",
                summary=f"Lifts the {CACHE_RULE_TB} TB ceiling. Installation guide 5.19, read 2026-12-19 in ManualsLib's copy.",
                details=L(
                    novice=(
                        "A fast drive for the appliance's notes on where each "
                        "piece of each backup is kept. Without it, the box "
                        f"may not use more than {CACHE_RULE_TB} TB, however "
                        "many hard drives it has. With it, nothing looks "
                        "different until more hard drives arrive."
                    ),
                    standard=(
                        "'If you increase the capacity of the DM5500 to more "
                        f"than {CACHE_RULE_TB} TB usable capacity, a 3.84 TB "
                        "cache SSD is required in slot 3.' It takes the "
                        f"metadata cache from 1.92 to {cache_tb(FULL_SERVER):.2f} "
                        "TB and is not counted as capacity."
                    ),
                    expert=f"Metadata cache 1.92 -> {cache_tb(FULL_SERVER):.2f} TB; gate at {CACHE_RULE_TB} TB.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="enclosures",
        name="Expansion enclosures",
        blurb=f"2U boxes of {ENCLOSURE_HDDS} drives that extend a full server.",
        limits="Up to three, each shipped full, on a 96 TB server only",
        region_ids=["enclosure-1", "enclosure-2", "enclosure-3"],
        options=[_enclosures(1), _enclosures(2), _enclosures(3)],
    ),
    CatalogCategory(
        id="licence",
        name="Capacity licence",
        blurb="A file that says how much of the allowance may be used.",
        limits=f"{LICENCE_STEP_TB} TB steps to {MAX_LICENCE_TB} TB",
        region_ids=["licence"],
        options=[
            CatalogOption(
                id="licence-default",
                name=f"Default {DEFAULT_LICENCE_TB} TB",
                summary=f"Comes with the appliance and runs {DEFAULT_LICENCE_DAYS} days. {_INFOHUB}.",
                details=L(
                    novice=(
                        f"The appliance can be used on the day it arrives, up "
                        f"to {DEFAULT_LICENCE_TB} TB, without loading any "
                        f"file. That permission ends after "
                        f"{DEFAULT_LICENCE_DAYS} days, so a lasting one has "
                        "to be in place before then."
                    ),
                    standard=(
                        f"'The default capacity license of "
                        f"{DEFAULT_LICENCE_TB} TB is valid for "
                        f"{DEFAULT_LICENCE_DAYS} days, as noted by warnings in "
                        "the appliance UI.' A permanent licence replaces it."
                    ),
                    expert=f"{DEFAULT_LICENCE_TB} TB, {DEFAULT_LICENCE_DAYS} days.",
                ),
            ),
            CatalogOption(
                id="licence-step",
                name=f"{LICENCE_STEP_TB} TB step",
                summary=f"{len(LADDER)} sizes from {LADDER[0]} to {LADDER[-1]} TB. {_INFOHUB}.",
                details=L(
                    novice=(
                        f"Space is bought {LICENCE_STEP_TB} TB at a time and "
                        "loaded as a file. The box is not opened. The last "
                        f"step is {LADDER[-1] - LADDER[-2]} TB, because the "
                        f"top size, {MAX_LICENCE_TB}, cannot be reached by "
                        "counting in twelves."
                    ),
                    standard=(
                        f"'Licenses are available in {LICENCE_STEP_TB} TB "
                        f"increments to a maximum of {MAX_LICENCE_TB} TB.' "
                        f"{MAX_LICENCE_TB} is not a multiple of "
                        f"{LICENCE_STEP_TB}, so the steps run {LADDER[0]} to "
                        f"{LADDER[-2]} evenly and end with one of "
                        f"{LADDER[-1] - LADDER[-2]} TB."
                    ),
                    expert=f"{LADDER[0]}..{LADDER[-2]} by {LICENCE_STEP_TB}, then {MAX_LICENCE_TB}.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cloud",
        name="Cloud Tier",
        blurb="Older copies can move to object storage outside the box.",
        limits=f"{CLOUD_PER_ACTIVE}:1 against usable capacity",
        region_ids=["cloud-tier"],
        options=[
            CatalogOption(
                id="cloud-tier-2-to-1",
                name="Cloud Tier",
                summary=f"Up to {CLOUD_PER_ACTIVE} TB out for each usable TB in. {_INFOHUB}.",
                details=L(
                    novice=(
                        "Rented storage for copies that must be kept but are "
                        "rarely needed. It can hold up to twice what the box "
                        "may use. Getting something back from it is slower, "
                        "and the quickest recovery methods do not work on it."
                    ),
                    standard=(
                        "Dell gives the Cloud Tier as 2:1 beside usable "
                        "capacity and notes that copies moved there cannot be "
                        "used for quick recovery. The trace shows its ceiling "
                        "only."
                    ),
                    expert=f"{CLOUD_PER_ACTIVE}:1 object tier, no quick recovery.",
                ),
            ),
        ],
    ),
]
