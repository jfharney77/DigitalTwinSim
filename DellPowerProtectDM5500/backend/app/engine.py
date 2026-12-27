"""Pure engine for one PowerProtect DM5500 growing from 24 to 256 TB.

``simulate()`` returns the deterministic trace of one appliance: 13 drives in
24 slots, the software starting, a 24 TB licence that fills, then the order
growth has to follow: a cache SSD in slot 3, ten more hard drives, licences
in 12 TB steps, and three enclosures. Same purity rule as every other twin in
this repo: no FastAPI, no IO, no timers.

The one idea: a terabyte has to pass three counts before a backup can use it.
The drives have to be fitted, the cache has to be large enough for Dell to
allow it, and it has to be licensed. Every counter comes from
``app.capacity`` and from what is fitted; nothing is typed in.

``simulate("drives-before-cache")`` is the same story with the ten hard
drives fitted while slot 3 is still empty. The default trace does not change
when it is asked for.

Illustrative here: how much is stored at each step, the order in which a
customer grows, and every elapsed day. The rule that a licence waits for the
hardware is the twin's reading of Dell's table; no page read says what the
appliance does if somebody tries it the other way.
"""

from __future__ import annotations

from .capacity import (
    BASE,
    BASE_HDDS,
    BASE_USABLE_TB,
    CACHE_BASE_TB,
    CACHE_RULE_TB,
    CACHE_SECOND_TB,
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
    MAX_ENCLOSURES,
    MAX_LICENCE_TB,
    MAX_USABLE_TB,
    SECOND_CACHE_SLOT,
    SERVER_HDD_TB,
    SERVER_SLOTS,
    SLOT_ROLES,
    UI_INSTALLED_TWO_ENCLOSURES_TB,
    Fitted,
    allowed_tb,
    cache_gb_per_tb,
    cache_tb,
    capacity_above_cache_tb,
    hardware_for,
    idle_hdds,
    last_step_tb,
    licensed_above_fitted_tb,
    raw_tb,
    steps_between,
)
from .leveling import L
from .models import Arithmetic, BuildRow, CapacityState, Rung

PHASES = (
    "racked", "stack", "licensed", "fill", "cache", "drives", "ladder",
    "enclosure-1", "enclosure-2", "enclosure-3", "steady",
)
DRIVES_BEFORE_CACHE = "drives-before-cache"
#: The other order: the hard drives go in first.
PHASES_DRIVES_FIRST = (
    "racked", "stack", "licensed", "fill", "drives", "cache", "ladder",
    "enclosure-1", "enclosure-2", "enclosure-3", "steady",
)

#: 2 boot + 1 cache + 2 internal + 8 customer. Slot 3 is a filler.
_DRIVES0 = SERVER_SLOTS - EXPANSION_HDDS - 1

NOTE = (
    "The twin takes Dell's table as it stands. Dell does not say, on any page "
    "read, how raw terabytes become usable ones, so the gap between the two is "
    "shown and not explained."
)


def slot_fill(f: Fitted) -> list[str]:
    """What is behind each of the 24 slots."""
    out = []
    customer_seen = 0
    for i, role in enumerate(SLOT_ROLES):
        if i == SECOND_CACHE_SLOT and not f.second_cache:
            out.append("filler")
        elif role == "customer":
            out.append("customer" if customer_seen < f.customer_hdds else "filler")
            customer_seen += 1
        else:
            out.append(role)
    return out


def _counters(f: Fitted, *, licensed: int, stored: int, came_from: int | None = None) -> dict:
    """Every counter of one step, from what is fitted and licensed."""
    allowed = allowed_tb(f)
    return dict(
        slots=slot_fill(f),
        customer_drives=f.customer_hdds,
        slot_three_filled=f.second_cache,
        enclosures=f.enclosures,
        idle_drives=idle_hdds(f),
        raw_tb=raw_tb(f),
        allowed_tb=allowed,
        licensed_tb=licensed,
        stored_tb=stored,
        cloud_tier_tb=CLOUD_PER_ACTIVE * licensed,
        cache_tb=round(cache_tb(f), 2),
        cache_gb_per_tb=round(cache_gb_per_tb(f, allowed), 1),
        steps_bought=[] if came_from is None else list(steps_between(came_from, licensed)),
        last_step_tb=0 if licensed == 0 else last_step_tb(licensed),
        licensed_above_fitted_tb=licensed_above_fitted_tb(f, licensed),
        capacity_above_cache_tb=capacity_above_cache_tb(f, licensed),
    )


# --- the arithmetic block -------------------------------------------------------


def _build_row(id_: str, name: str, drives: str, f: Fitted, before: int, source: str) -> BuildRow:
    allowed = allowed_tb(f)
    return BuildRow(
        id=id_, name=name, drives=drives, raw_tb=raw_tb(f), allowed_tb=allowed,
        added_tb=allowed - before, usable_over_raw=round(allowed / raw_tb(f), 2),
        cache_tb=round(cache_tb(f), 2),
        cache_gb_per_tb=round(cache_gb_per_tb(f, allowed), 1), source=source,
    )


def build_rows() -> list[BuildRow]:
    rows = [
        _build_row(
            "server-24", f"Server, {_DRIVES0} drives", f"{BASE_HDDS} x {SERVER_HDD_TB} TB",
            BASE, 0, "Dell InfoHub paper, read 2026-12-19",
        ),
        _build_row(
            "server-96", f"Server, {SERVER_SLOTS} drives", f"{FULL_HDDS} x {SERVER_HDD_TB} TB",
            FULL_SERVER, BASE_USABLE_TB, "Dell InfoHub paper, read 2026-12-19",
        ),
    ]
    sources = {
        1: "144 TB from Dell's 5.15 guide, read 2026-12-12; drives from the InfoHub paper",
        2: "192 TB from Dell's 5.15 guide, read 2026-12-12; drives from the InfoHub paper",
        3: "Dell InfoHub paper, read 2026-12-19",
    }
    for n in range(1, MAX_ENCLOSURES + 1):
        rows.append(_build_row(
            f"enclosures-{n}", f"Full server and {n} enclosure{'s' if n > 1 else ''}",
            f"{FULL_HDDS} x {SERVER_HDD_TB} TB + {n * ENCLOSURE_HDDS} x {ENCLOSURE_HDD_TB} TB",
            Fitted(FULL_HDDS, True, n), MAX_USABLE_TB[n - 1], sources[n],
        ))
    return rows


def rungs() -> list[Rung]:
    out = []
    for tb in LADDER:
        f = hardware_for(tb)
        out.append(Rung(
            tb=tb, step_tb=last_step_tb(tb), customer_drives=f.customer_hdds,
            slot_three=f.second_cache, enclosures=f.enclosures, raw_tb=raw_tb(f),
            cache_gb_per_tb=round(cache_gb_per_tb(f, tb), 1),
        ))
    return out


ARITHMETIC = Arithmetic(
    ladder=rungs(),
    builds=build_rows(),
    cache_rule_tb=CACHE_RULE_TB,
    licence_step_tb=LICENCE_STEP_TB,
    max_licence_tb=MAX_LICENCE_TB,
    default_licence_tb=DEFAULT_LICENCE_TB,
    default_licence_days=DEFAULT_LICENCE_DAYS,
    cloud_per_active=CLOUD_PER_ACTIVE,
    ui_installed_two_enclosures_tb=UI_INSTALLED_TWO_ENCLOSURES_TB,
    note=NOTE,
)


# --- the trace --------------------------------------------------------------------

_BASE_SLOTS = ["boot", "cache-slot-2", "internal", "customer-base"]
_SERVER = [*_BASE_SLOTS, "cache-slot-3", "customer-expansion"]
_RAW0, _RAW1 = raw_tb(BASE), raw_tb(FULL_SERVER)
_GB0 = cache_gb_per_tb(BASE, BASE_USABLE_TB)
_GB1 = cache_gb_per_tb(FULL_SERVER, MAX_USABLE_TB[0])
_TEN_TB = EXPANSION_HDDS * SERVER_HDD_TB
_ENC_TB = ENCLOSURE_HDDS * ENCLOSURE_HDD_TB
#: Illustrative: backups stored at the end of each step.
_STORED = {"ladder": 60, "enclosure-1": 108, "enclosure-2": 156, "enclosure-3": 204, "steady": 228}


def _growth_steps(drives_first: bool) -> list[CapacityState]:
    """The two steps that get the server from 24 to 96 TB allowed, in either
    order."""
    n = BASE_USABLE_TB
    if drives_first:
        only_drives = Fitted(FULL_HDDS, False, 0)
        drives = CapacityState(
            step=4, phase="drives",
            label=f"Ten more drives go in first; Dell still allows {n} TB",
            description=L(
                novice=(
                    f"The space is full, so ten more hard drives are put in "
                    f"the empty slots. That is {_TEN_TB} TB of new disk. "
                    f"The amount Dell allows does not move. It was {n} TB "
                    f"and it is still {n} TB, because slot {SECOND_CACHE_SLOT} "
                    f"has no drive in it. That slot is for a fast drive "
                    f"where the appliance keeps its notes about where every "
                    f"piece of every backup is. Dell's guide says those "
                    f"notes need a second fast drive before the appliance "
                    f"may go past {n} TB. So ten new drives are in the box "
                    f"and cannot be used yet."
                ),
                plain=(
                    f"Ten 12 TB drives fill slots 14 to 23 while slot "
                    f"{SECOND_CACHE_SLOT} is still empty. Disk in the box "
                    f"goes from {_RAW0} to {_RAW1} TB. The allowance stays "
                    f"at {n} TB, because Dell requires a second cache SSD "
                    f"above that. The ten drives are idle."
                ),
                standard=(
                    f"The same ten drives, fitted before the cache SSD. Raw "
                    f"customer capacity goes from {_RAW0} to {_RAW1} TB and "
                    f"the allowance stays at {n} TB. Dell's installation "
                    f"guide: above {n} TB usable, 'a 3.84 TB cache SSD is "
                    f"required in slot {SECOND_CACHE_SLOT}'. {EXPANSION_HDDS} "
                    f"drives idle, {_TEN_TB} TB of them. The twin applies the "
                    f"rule as written; no page read says what the appliance "
                    f"itself shows in this state."
                ),
                technical=(
                    f"{EXPANSION_HDDS} x {SERVER_HDD_TB} TB added with slot "
                    f"{SECOND_CACHE_SLOT} a filler: raw {_RAW0} to {_RAW1} TB, "
                    f"allowance min({MAX_USABLE_TB[0]}, {CACHE_RULE_TB}) = {n} TB. "
                    f"{EXPANSION_HDDS} drives idle. Appliance behaviour here is "
                    f"not documented on the pages read."
                ),
                expert=f"Drives without slot 3: raw {_RAW1}, allowed {n}. {EXPANSION_HDDS} HDDs idle.",
            ),
            active_regions=["customer-expansion", "cache-slot-3"],
            software_up=True, elapsed_days=210, cycle_cost=5,
            **_counters(only_drives, licensed=n, stored=n),
        )
        cache = CapacityState(
            step=5, phase="cache",
            label=f"One SSD in slot {SECOND_CACHE_SLOT} releases {MAX_USABLE_TB[0] - n} TB",
            description=L(
                novice=(
                    f"Now the fast drive goes into slot {SECOND_CACHE_SLOT}. "
                    f"No backup will be counted on it. Even so, the amount "
                    f"Dell allows jumps from {n} to {MAX_USABLE_TB[0]} TB at "
                    f"once, because the ten hard drives that were waiting now "
                    f"count. The licence is the only thing left to change: it "
                    f"still says {n} TB."
                ),
                plain=(
                    f"The 3.84 TB cache SSD goes into slot "
                    f"{SECOND_CACHE_SLOT}. Raw capacity does not change. The "
                    f"allowance goes from {n} to {MAX_USABLE_TB[0]} TB, since "
                    f"the ten idle drives now count. The licence still reads "
                    f"{n} TB."
                ),
                standard=(
                    f"The 3.84 TB cache SSD is fitted. Raw stays at {_RAW1} "
                    f"TB, because the SSD is cache and not capacity, and the "
                    f"allowance goes from {n} to {MAX_USABLE_TB[0]} TB: one "
                    f"drive releases the ten that were idle. Cache is now "
                    f"{CACHE_BASE_TB} + {CACHE_SECOND_TB} = "
                    f"{cache_tb(FULL_SERVER):.2f} TB. The licence is still "
                    f"{n} TB."
                ),
                technical=(
                    f"Slot {SECOND_CACHE_SLOT} filled: cache "
                    f"{cache_tb(FULL_SERVER):.2f} TB, raw unchanged at {_RAW1} "
                    f"TB, allowance {n} to {MAX_USABLE_TB[0]} TB, 0 idle. "
                    f"Licence {n} TB."
                ),
                expert=f"Slot 3 in: allowed {n} -> {MAX_USABLE_TB[0]}, raw unchanged.",
            ),
            active_regions=["cache-slot-3", "cache-slot-2", "customer-expansion"],
            software_up=True, elapsed_days=214, cycle_cost=4,
            **_counters(FULL_SERVER, licensed=n, stored=n),
        )
        return [drives, cache]

    only_cache = Fitted(BASE_HDDS, True, 0)
    cache = CapacityState(
        step=4, phase="cache",
        label=f"Slot {SECOND_CACHE_SLOT} gets a cache SSD first; the allowance stays at {n} TB",
        description=L(
            novice=(
                f"The space is full and more is needed. The first thing to buy "
                f"is not a hard drive. It is a fast drive for slot "
                f"{SECOND_CACHE_SLOT}, which holds the appliance's notes on "
                f"where every piece of every backup is. Dell's guide says the "
                f"appliance may not go past {n} TB without it. Putting it in "
                f"adds nothing you can store backups on: the amount allowed "
                f"was {n} TB before and is {n} TB after. But without it, the "
                f"25th terabyte would never be allowed, however many hard "
                f"drives were added."
            ),
            plain=(
                f"The first part bought for growth is a 3.84 TB cache SSD in "
                f"slot {SECOND_CACHE_SLOT}. It holds metadata, the index of "
                f"where backup data sits. Dell requires it above {n} TB. The "
                f"allowance is still {n} TB, because no hard drive has been "
                f"added. What it changes is what may come next."
            ),
            standard=(
                f"A 3.84 TB SSD replaces the filler in slot "
                f"{SECOND_CACHE_SLOT}, beside the 1.92 TB one in slot 2. Both "
                f"cache protection-storage metadata. Dell's installation "
                f"guide: 'If you increase the capacity of the DM5500 to more "
                f"than {n} TB usable capacity, a 3.84 TB cache SSD is required "
                f"in slot {SECOND_CACHE_SLOT}.' Cache goes from "
                f"{CACHE_BASE_TB} to {cache_tb(only_cache):.2f} TB; raw stays "
                f"at {_RAW0} TB and the allowance at {n} TB. The 25th "
                f"terabyte waits for a drive that is not counted as capacity."
            ),
            technical=(
                f"Slot {SECOND_CACHE_SLOT}: filler to 3.84 TB metadata cache "
                f"SSD, required above {n} TB usable (Dell). Cache "
                f"{CACHE_BASE_TB} to {cache_tb(only_cache):.2f} TB; raw "
                f"{_RAW0} TB and allowance {n} TB unchanged, since the drive "
                f"limit still binds."
            ),
            expert=f"3.84 TB SSD in slot 3, required >{n} TB. Raw {_RAW0}, allowed {n}: unchanged.",
        ),
        active_regions=["cache-slot-3", "cache-slot-2"],
        software_up=True, elapsed_days=210, cycle_cost=5,
        **_counters(only_cache, licensed=n, stored=n),
    )
    drives = CapacityState(
        step=5, phase="drives",
        label=f"Ten drives later: {_RAW1} TB fitted, {MAX_USABLE_TB[0]} allowed, {n} licensed",
        description=L(
            novice=(
                f"Now ten more hard drives go into the empty slots. Look at "
                f"the three numbers. The drives add up to {_RAW1} TB. Dell "
                f"allows {MAX_USABLE_TB[0]} TB of that to be used. The "
                f"licence, which is what was paid for, says {n} TB. All three "
                f"describe the same box on the same day, and only the "
                f"smallest one tells you how much you can back up. Dell does "
                f"not explain, on the pages we read, why {_RAW1} becomes "
                f"{MAX_USABLE_TB[0]}."
            ),
            plain=(
                f"Ten 12 TB drives fill slots 14 to 23. The box now holds "
                f"{FULL_HDDS} x {SERVER_HDD_TB} = {_RAW1} TB of customer "
                f"drives, Dell allows {MAX_USABLE_TB[0]} TB, and the licence "
                f"still says {n} TB. A backup can use the smallest of the "
                f"three. Dell's pages do not say how {_RAW1} becomes "
                f"{MAX_USABLE_TB[0]}."
            ),
            standard=(
                f"Slots 14 to 23 take ten 12 TB drives, which fills all "
                f"{SERVER_SLOTS}. One box, three capacities: {FULL_HDDS} x "
                f"{SERVER_HDD_TB} = {_RAW1} TB fitted, {MAX_USABLE_TB[0]} TB "
                f"allowed, {n} TB licensed. Only the smallest is usable "
                f"today. Allowed over fitted is "
                f"{MAX_USABLE_TB[0] / _RAW1:.2f}; no page read explains the "
                f"gap, and the twin does not guess. Cache per terabyte "
                f"allowed falls from {_GB0:.0f} to {_GB1:.0f} GB, because the "
                f"drives grew fourfold in allowance and the cache threefold."
            ),
            technical=(
                f"{FULL_HDDS} x {SERVER_HDD_TB} TB = {_RAW1} TB raw, "
                f"{MAX_USABLE_TB[0]} TB allowed ("
                f"{MAX_USABLE_TB[0] / _RAW1:.2f}), {n} TB licensed. Layout "
                f"overhead undocumented on the pages read. Cache "
                f"{_GB0:.0f} to {_GB1:.0f} GB/TB."
            ),
            expert=f"Raw {_RAW1}, allowed {MAX_USABLE_TB[0]}, licensed {n}. Cache {_GB1:.0f} GB/TB.",
        ),
        active_regions=["customer-expansion", "customer-base", "licence"],
        software_up=True, elapsed_days=212, cycle_cost=4,
        **_counters(FULL_SERVER, licensed=n, stored=n),
    )
    return [cache, drives]


def simulate(scenario: str | None = None) -> list[CapacityState]:
    """The appliance from dark to 256 TB. ``scenario`` may be
    ``drives-before-cache``."""
    if scenario not in (None, DRIVES_BEFORE_CACHE):
        raise KeyError(scenario)
    drives_first = scenario == DRIVES_BEFORE_CACHE
    n = BASE_USABLE_TB
    full = MAX_USABLE_TB[0]
    climb = steps_between(n, full)

    states = [
        CapacityState(
            step=0, phase="racked",
            label=f"One 2U box, {_DRIVES0} drives in {SERVER_SLOTS} slots, dark",
            description=L(
                novice=(
                    f"This is a Dell PowerProtect DM5500, a single box for "
                    f"keeping backups. Many companies buy the backup software "
                    f"and the storage for it separately. Here both are in one "
                    f"box. It has {SERVER_SLOTS} slots for drives and "
                    f"{_DRIVES0} are filled. Two hold the software that starts the machine. "
                    f"One is a fast drive for notes about the backups. Two "
                    f"are for the appliance itself. Only the last "
                    f"{BASE_HDDS} hold backups, and together they are "
                    f"{_RAW0} TB of disk. The rest of the slots have blank "
                    f"covers. The question is how much of that disk you may "
                    f"actually use."
                ),
                plain=(
                    f"A PowerProtect DM5500, racked and off: backup software "
                    f"and its storage in one 2U server. {_DRIVES0} "
                    f"of {SERVER_SLOTS} slots are filled: two boot SSDs, one "
                    f"cache SSD, two internal hard drives and {BASE_HDDS} for "
                    f"backups. Those {BASE_HDDS} are {_RAW0} TB of disk. The "
                    f"other ten slots have fillers, and so does slot "
                    f"{SECOND_CACHE_SLOT}."
                ),
                standard=(
                    f"A PowerProtect Data Manager Appliance DM5500 in its "
                    f"smaller build. Dell fills slots 0 to 13 except slot "
                    f"{SECOND_CACHE_SLOT}, so {_DRIVES0} drives are in: two "
                    f"boot SSDs, one 1.92 TB cache SSD in slot 2, two 12 TB "
                    f"internal drives, and {BASE_HDDS} x {SERVER_HDD_TB} = "
                    f"{_RAW0} TB of customer drives. Dell sells this build "
                    f"for up to {n} TB. Nothing is powered or licensed."
                ),
                technical=(
                    f"DM5500, 24 TB build: 2 boot SSD, 1 x 1.92 TB cache, "
                    f"2 + {BASE_HDDS} x {SERVER_HDD_TB} TB HDD. Raw customer "
                    f"{_RAW0} TB, allowance {n} TB, slot {SECOND_CACHE_SLOT} "
                    f"and slots 14 to 23 fillers. Dark."
                ),
                expert=f"24 TB build: raw {_RAW0}, allowed {n}, slot 3 empty. Off.",
            ),
            active_regions=[],
            elapsed_days=0,
            **_counters(BASE, licensed=0, stored=0),
        ),
        CapacityState(
            step=1, phase="stack",
            label=f"The software starts with a {DEFAULT_LICENCE_TB} TB licence for {DEFAULT_LICENCE_DAYS} days",
            description=L(
                novice=(
                    f"The box is switched on. The backup program and the "
                    f"storage come up together, and both are run from one set "
                    f"of web pages. The appliance arrives with permission to "
                    f"use {DEFAULT_LICENCE_TB} TB, and that permission runs "
                    f"out after {DEFAULT_LICENCE_DAYS} days. So on the first "
                    f"day there are {_RAW0} TB of disk for backups, Dell "
                    f"allows {n} TB of it on this build, and you may use "
                    f"{DEFAULT_LICENCE_TB}."
                ),
                plain=(
                    f"First power-on. Data Manager and its storage start "
                    f"together and are managed from the same web pages. Dell "
                    f"ships a default licence of {DEFAULT_LICENCE_TB} TB, "
                    f"valid for {DEFAULT_LICENCE_DAYS} days. Already there "
                    f"are three numbers: {_RAW0} TB of drives, {n} TB "
                    f"allowed, {DEFAULT_LICENCE_TB} TB licensed."
                ),
                standard=(
                    f"First boot brings up PowerProtect Data Manager and the "
                    f"integrated protection storage as one system with one "
                    f"web interface. Dell's InfoHub paper says the appliance "
                    f"comes with a default licence of {DEFAULT_LICENCE_TB} TB "
                    f"that is valid for {DEFAULT_LICENCE_DAYS} days. Three "
                    f"capacities exist from this moment: {_RAW0} TB fitted, "
                    f"{n} TB allowed, {DEFAULT_LICENCE_TB} TB licensed."
                ),
                technical=(
                    f"Integrated Data Manager and protection storage up, one "
                    f"UI. Default licence {DEFAULT_LICENCE_TB} TB, "
                    f"{DEFAULT_LICENCE_DAYS} days. Raw {_RAW0} / allowed {n} "
                    f"/ licensed {DEFAULT_LICENCE_TB} TB."
                ),
                expert=f"Stack up; default {DEFAULT_LICENCE_TB} TB, {DEFAULT_LICENCE_DAYS} d. {_RAW0}/{n}/{DEFAULT_LICENCE_TB}.",
            ),
            active_regions=["data-manager", "licence", *_BASE_SLOTS],
            software_up=True, elapsed_days=1, cycle_cost=3,
            **_counters(BASE, licensed=DEFAULT_LICENCE_TB, stored=0, came_from=0),
        ),
        CapacityState(
            step=2, phase="licensed",
            label=f"A permanent licence takes it to {n} TB, the most this build allows",
            description=L(
                novice=(
                    f"A licence file is loaded and the appliance may now use "
                    f"{n} TB for as long as it runs. Dell sells licences in "
                    f"steps of {LICENCE_STEP_TB} TB, so this is the second "
                    f"step. It is also the last one this set of drives can "
                    f"take. Nothing inside the box moved. A file changed, and "
                    f"the usable space doubled."
                ),
                plain=(
                    f"A permanent licence replaces the default. Licences rise "
                    f"in {LICENCE_STEP_TB} TB steps, so this one goes from "
                    f"{DEFAULT_LICENCE_TB} to {n} TB. That is also the most "
                    f"Dell allows for this build. No hardware changed."
                ),
                standard=(
                    f"A permanent licence file takes the appliance from "
                    f"{DEFAULT_LICENCE_TB} to {n} TB, one step of "
                    f"{LICENCE_STEP_TB}. Licensed now equals allowed, with "
                    f"{_RAW0} TB fitted: {n} / {_RAW0} = {n / _RAW0:.2f}. "
                    f"That ratio comes from a sales limit as well as from the "
                    f"storage layout: the full server gets "
                    f"{full / _RAW1:.2f} from the same kind of drive."
                ),
                technical=(
                    f"Permanent licence, +{LICENCE_STEP_TB} TB: licensed = "
                    f"allowed = {n} TB on {_RAW0} TB raw ({n / _RAW0:.2f}; the "
                    f"full server reaches {full / _RAW1:.2f})."
                ),
                expert=f"Licensed = allowed = {n} of {_RAW0} raw.",
            ),
            active_regions=["licence", "data-manager"],
            software_up=True, elapsed_days=5,
            **_counters(BASE, licensed=n, stored=0, came_from=DEFAULT_LICENCE_TB),
        ),
        CapacityState(
            step=3, phase="fill",
            label=f"Backups fill {n} TB; {_RAW0} TB of drives are in the box",
            description=L(
                novice=(
                    f"Months of backups arrive until the {n} TB is used up. "
                    f"Someone looks at the box, counts {BASE_HDDS} drives of "
                    f"{SERVER_HDD_TB} TB and asks why {_RAW0} TB of disk is "
                    f"full at {n}. Another licence will not help: {n} TB is "
                    f"all that Dell allows on this set of drives. To go "
                    f"further, something has to go into the box. The next "
                    f"step is about what goes in first."
                ),
                plain=(
                    f"Backups use the whole {n} TB. The box has {_RAW0} TB of "
                    f"customer drives, but the allowance for this build is "
                    f"{n} TB, so a bigger licence cannot be used. Growth now "
                    f"needs hardware. How fast it filled is an example."
                ),
                standard=(
                    f"Stored backups reach {n} TB (illustrative; counted after "
                    f"deduplication). Licensed, allowed and stored are now the "
                    f"same number, on {_RAW0} TB of drives. The next licence "
                    f"step is {climb[0]} TB, and this hardware does not allow "
                    f"it: Dell's larger build needs {FULL_HDDS} customer "
                    f"drives and a second cache SSD. The order in which those "
                    f"two arrive is the next step."
                ),
                technical=(
                    f"Stored {n} TB (illustrative, post-dedupe) = licensed = "
                    f"allowed. Next rung {climb[0]} TB needs {FULL_HDDS} "
                    f"customer HDDs and the slot {SECOND_CACHE_SLOT} SSD."
                ),
                expert=f"Full at {n}. Next rung {climb[0]}: needs slot 3 + {EXPANSION_HDDS} HDDs.",
            ),
            active_regions=["customer-base", "data-manager", "licence"],
            software_up=True, elapsed_days=200, cycle_cost=3,
            **_counters(BASE, licensed=n, stored=n),
        ),
        *_growth_steps(drives_first),
        CapacityState(
            step=6, phase="ladder",
            label=f"Six licence steps of {LICENCE_STEP_TB} TB climb to {full} TB",
            description=L(
                novice=(
                    f"The hardware is ready, so from here growing means "
                    f"buying licences. Each one adds {LICENCE_STEP_TB} TB: "
                    f"{', '.join(map(str, climb))}. That makes "
                    f"{len(climb)} steps, and nobody has to open the box for "
                    f"any of them. At {full} TB the licence meets what Dell "
                    f"allows, and every drive slot is taken. The next "
                    f"terabyte will need another box."
                ),
                plain=(
                    f"The licence climbs {', '.join(map(str, climb))}: "
                    f"{len(climb)} steps of {LICENCE_STEP_TB} TB on hardware "
                    f"that is already there. It stops at {full} TB, where "
                    f"licensed equals allowed and all {SERVER_SLOTS} slots "
                    f"are full."
                ),
                standard=(
                    f"The licence goes {', '.join(map(str, climb))} TB as "
                    f"space is needed: {len(climb)} steps of "
                    f"{LICENCE_STEP_TB}, and no hardware for any of them. "
                    f"Dell sells the server for up to {full} TB in 2U. At "
                    f"{full} TB licensed equals allowed and all "
                    f"{SERVER_SLOTS} slots are full, so anything more goes "
                    f"outside the server."
                ),
                technical=(
                    f"{len(climb)} x {LICENCE_STEP_TB} TB rungs, {climb[0]} "
                    f"to {climb[-1]} TB, licence only. Licensed = allowed = "
                    f"{full} TB; 0 free bays."
                ),
                expert=f"{climb[0]}..{climb[-1]} in {len(climb)} rungs, no hardware. Bays full.",
            ),
            active_regions=["licence", "data-manager", "customer-base", "customer-expansion"],
            software_up=True, elapsed_days=500, cycle_cost=4,
            **_counters(FULL_SERVER, licensed=full, stored=_STORED["ladder"], came_from=n),
        ),
    ]

    for k in (1, 2):
        before, now = MAX_USABLE_TB[k - 1], MAX_USABLE_TB[k]
        f = Fitted(FULL_HDDS, True, k)
        raw = raw_tb(f)
        bought = steps_between(before, now)
        rung_list = ", ".join(map(str, bought))
        gb = cache_gb_per_tb(f, now)
        if k == 1:
            label = f"The first enclosure: {_ENC_TB} TB of drives, {now - before} TB more allowed"
            novice_extra = (
                f"A second box goes under the first, with {ENCLOSURE_HDDS} "
                f"hard drives in it. It arrives full, so there is no "
                f"half-size version to buy."
            )
            standard_extra = (
                f"Enclosures go only on a full {full} TB server, and each one "
                f"holds {ENCLOSURE_HDDS} x {ENCLOSURE_HDD_TB} TB drives. Every "
                f"bay in it is a hard drive, so it has no room for cache: the "
                f"{cache_tb(f):.2f} TB of SSD in the server now covers {now} "
                f"TB, {gb:.0f} GB a terabyte."
            )
        else:
            label = f"The second enclosure: {now} TB, whatever the appliance's own page says"
            novice_extra = (
                f"Another box of {ENCLOSURE_HDDS} drives. At this size a Dell "
                f"support note reports that the appliance's own screen says "
                f"{UI_INSTALLED_TWO_ENCLOSURES_TB} TB is installed. That is "
                f"{UI_INSTALLED_TWO_ENCLOSURES_TB - now} TB more than any "
                f"licence for this set of boxes. The licence is the number to "
                f"trust."
            )
            standard_extra = (
                f"A Dell support article (read here only in a search engine's "
                f"summary) says the expansion page shows "
                f"{UI_INSTALLED_TWO_ENCLOSURES_TB} TB of installed capacity at "
                f"this size while the largest licence is {now} TB. Cache is "
                f"down to {gb:.0f} GB a terabyte."
            )
        states.append(CapacityState(
            step=6 + k, phase=f"enclosure-{k}",
            label=label,
            description=L(
                novice=(
                    f"{novice_extra} Disk for backups goes from "
                    f"{raw - _ENC_TB} to {raw} TB, and Dell allows {now} TB "
                    f"of it. Licences climb again in steps of "
                    f"{LICENCE_STEP_TB}: {rung_list}."
                ),
                plain=(
                    f"Enclosure {k} adds {ENCLOSURE_HDDS} x "
                    f"{ENCLOSURE_HDD_TB} = {_ENC_TB} TB of drives. Fitted is "
                    f"{raw} TB and allowed {now} TB. The licence takes "
                    f"{len(bought)} steps: {rung_list}."
                    + (f" Dell's support note says the appliance shows "
                       f"{UI_INSTALLED_TWO_ENCLOSURES_TB} TB installed here; "
                       f"{now} is the most that can be licensed." if k == 2 else "")
                ),
                standard=(
                    f"Enclosure {k} is attached: {raw - _ENC_TB} + {_ENC_TB} "
                    f"= {raw} TB fitted, {now} TB allowed, licensed through "
                    f"{rung_list}. {standard_extra}"
                ),
                technical=(
                    f"+{ENCLOSURE_HDDS} x {ENCLOSURE_HDD_TB} TB: raw {raw}, "
                    f"allowed {now} (+{now - before}), rungs {rung_list}. "
                    f"Cache {gb:.0f} GB/TB, no SSD in the enclosure."
                    + (f" UI shows {UI_INSTALLED_TWO_ENCLOSURES_TB} TB "
                       f"installed (Dell KB, summary only)." if k == 2 else "")
                ),
                expert=f"Enc {k}: raw {raw}, allowed {now}, cache {gb:.0f} GB/TB.",
            ),
            active_regions=[f"enclosure-{k}", "licence"],
            software_up=True, elapsed_days=500 + 250 * k, cycle_cost=3,
            **_counters(f, licensed=now, stored=_STORED[f"enclosure-{k}"], came_from=before),
        ))

    f3 = Fitted(FULL_HDDS, True, MAX_ENCLOSURES)
    before, top = MAX_USABLE_TB[2], MAX_USABLE_TB[3]
    raw3 = raw_tb(f3)
    last = last_step_tb(top)
    bought = steps_between(before, top)
    rung_list = ", ".join(map(str, bought))
    gb3 = cache_gb_per_tb(f3, top)
    twelve = MAX_LICENCE_TB // LICENCE_STEP_TB
    states += [
        CapacityState(
            step=9, phase="enclosure-3",
            label=f"The third enclosure, and a last step of {last} TB",
            description=L(
                novice=(
                    f"The last box goes on. It holds the same "
                    f"{ENCLOSURE_HDDS} drives as the other two, {_ENC_TB} TB, "
                    f"but Dell allows {top - before} TB more this time, not "
                    f"{MAX_USABLE_TB[1] - full}. The licence climbs "
                    f"{rung_list}. Look at the last jump: {last} TB, where "
                    f"every other step was {LICENCE_STEP_TB}. The top of the "
                    f"range is {top}, and {top} cannot be made out of twelves. "
                    f"{twelve} of them make {twelve * LICENCE_STEP_TB}. So "
                    f"one step had to be a different size, and Dell made it "
                    f"the last."
                ),
                plain=(
                    f"The third enclosure has the same {_ENC_TB} TB of drives "
                    f"as the others and raises the allowance by "
                    f"{top - before} TB, not {MAX_USABLE_TB[1] - full}. The "
                    f"licence climbs {rung_list}. The last step is {last} TB, "
                    f"because {top} is not a multiple of {LICENCE_STEP_TB}."
                ),
                standard=(
                    f"The third enclosure brings fitted drives to {raw3} TB "
                    f"and the allowance to {top} TB, the maximum. It adds "
                    f"{top - before} TB where the first two added "
                    f"{MAX_USABLE_TB[1] - full}, from identical drives; Dell "
                    f"does not say why. The licence climbs {rung_list}. Dell "
                    f"describes {LICENCE_STEP_TB} TB increments to a maximum "
                    f"of {top}, and {top} is not a multiple of "
                    f"{LICENCE_STEP_TB} ({twelve} x {LICENCE_STEP_TB} = "
                    f"{twelve * LICENCE_STEP_TB}), so one step must be uneven. "
                    f"Dell's table makes it the last, {bought[-2]} to {top}: "
                    f"{last} TB."
                ),
                technical=(
                    f"Raw {raw3}, allowed {top} (+{top - before} against +"
                    f"{MAX_USABLE_TB[1] - full} twice before). Rungs "
                    f"{rung_list}: final step {last} TB, since {top} mod "
                    f"{LICENCE_STEP_TB} = {top % LICENCE_STEP_TB}."
                ),
                expert=f"Enc 3: raw {raw3}, allowed {top}, final rung +{last}.",
            ),
            active_regions=["enclosure-3", "licence"],
            software_up=True, elapsed_days=1250, cycle_cost=4,
            **_counters(f3, licensed=top, stored=_STORED["enclosure-3"], came_from=before),
        ),
        CapacityState(
            step=10, phase="steady",
            label=f"The end of the box: {raw3} TB fitted, {top} allowed, {top} licensed",
            description=L(
                novice=(
                    f"This is as big as a DM5500 gets. There are {raw3} TB of "
                    f"drives for backups, and {top} TB of them can be used. "
                    f"Older copies can also be sent out to cloud storage, up "
                    f"to {CLOUD_PER_ACTIVE} times the licensed amount, which "
                    f"is {CLOUD_PER_ACTIVE * top} TB. Looking back, the "
                    f"licence was never ahead of what Dell allowed, and the "
                    f"space never went past what the fast drives could cover. "
                    f"Both of those counters stayed at zero the whole way."
                ),
                plain=(
                    f"The largest DM5500: {raw3} TB fitted, {top} TB allowed "
                    f"and licensed. A Cloud Tier can hold up to "
                    f"{CLOUD_PER_ACTIVE} times the licence, "
                    f"{CLOUD_PER_ACTIVE * top} TB, outside the box. On every "
                    f"step the licence stayed inside what the hardware "
                    f"allowed and the cache covered."
                ),
                standard=(
                    f"The largest configuration: {raw3} TB of customer "
                    f"drives, {top} TB usable and licensed, "
                    f"{top / raw3:.2f} of raw. Dell's paper gives the Cloud "
                    f"Tier as 2:1, so up to {CLOUD_PER_ACTIVE * top} TB more "
                    f"can sit in object storage. The {cache_tb(f3):.2f} TB of "
                    f"cache that covered {full} TB at {_GB1:.0f} GB a "
                    f"terabyte now covers {top} at {gb3:.1f}. Across the trace "
                    f"the licence never passed the allowance and the allowance "
                    f"never passed the cache rule."
                ),
                technical=(
                    f"Max: raw {raw3}, usable = licensed = {top} TB "
                    f"({top / raw3:.2f}), Cloud Tier to "
                    f"{CLOUD_PER_ACTIVE * top} TB (2:1). Cache {gb3:.1f} "
                    f"GB/TB. Both guard counters 0 throughout."
                ),
                expert=f"{raw3}/{top}/{top}; cloud {CLOUD_PER_ACTIVE * top}; cache {gb3:.1f} GB/TB.",
            ),
            active_regions=[
                "data-manager", "licence", "cloud-tier", *_SERVER,
                "enclosure-1", "enclosure-2", "enclosure-3",
            ],
            software_up=True, elapsed_days=1400, cycle_cost=2,
            **_counters(f3, licensed=top, stored=_STORED["steady"]),
        ),
    ]
    assert tuple(s.phase for s in states) == (PHASES_DRIVES_FIRST if drives_first else PHASES)
    return states
