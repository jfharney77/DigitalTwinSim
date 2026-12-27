"""The DM5500's three capacities as pure arithmetic: terabytes of drives
fitted, terabytes Dell allows for that hardware, and terabytes licensed.

Every number the twin shows comes from a function here or from a constant
here that names where it was read. Dell's terabytes are decimal and are used
as printed.

Sources, and how each was read:

* BEST_PRACTICES: Dell InfoHub, "Dell PowerProtect Data Manager Appliance:
  Configuration Best Practices", opened on dell.com 2026-12-19.
* GUIDE_519: the 5.19 Installation Guide (April 2025, Rev. 01), opened
  2026-12-19 in the copy ManualsLib publishes. Its capacity tables did not
  come through in that copy; the sentences quoted here did.
* GUIDE_515: the 5.15.0.0 Installation Guide page "DM5500 storage capacity",
  read for catalog item DCI-247 on 2026-12-12 and quoted from there. Dell's
  support site refuses this project's requests, so it was not re-read.
* KB_219227: Dell support article 000219227, through a search engine's
  summary on 2026-12-19, not opened.

What the two copies that were read settle for themselves: 24 bays, twenty
12 TB drives split 2 + 8 + 10, the cache rule above 24 TB, twelve 8 TB
drives an enclosure, 12 TB licence steps and the 256 TB maximum. Only the
table of slot numbers, and 144 and 192 TB for one and two enclosures, rest
on GUIDE_515 (192 is also in KB_219227).
"""

from __future__ import annotations

from typing import NamedTuple

# --- constants, each with its source -----------------------------------------

#: BEST_PRACTICES and GUIDE_519 (read 2026-12-19): two bays of 12 drives.
SERVER_SLOTS = 24
#: BEST_PRACTICES (read 2026-12-19): "20 x 12 TB hard drives".
SERVER_HDD_TB = 12
#: BEST_PRACTICES (read 2026-12-19): "2 for internal storage, 6+2 base for
#: protection storage, 10 expansions".
INTERNAL_HDDS = 2
BASE_HDDS = 8
EXPANSION_HDDS = 10
FULL_HDDS = BASE_HDDS + EXPANSION_HDDS
#: BEST_PRACTICES (read 2026-12-19): "1 x 1.92 TB, 1 x 3.84 TB cache SSD
#: (metadata cache, IA/IR)".
CACHE_BASE_TB = 1.92
CACHE_SECOND_TB = 3.84
#: GUIDE_519 (read 2026-12-19): "If you increase the capacity of the DM5500 to
#: more than 24 TB usable capacity, a 3.84 TB cache SSD is required in slot 3."
CACHE_RULE_TB = 24
#: BEST_PRACTICES and GUIDE_519 (read 2026-12-19): twelve 8 TB drives.
ENCLOSURE_HDDS = 12
ENCLOSURE_HDD_TB = 8
MAX_ENCLOSURES = 3
#: BEST_PRACTICES (read 2026-12-19): "equipped with a default storage capacity
#: license of 12 TB", "valid for 90 days".
DEFAULT_LICENCE_TB = 12
DEFAULT_LICENCE_DAYS = 90
#: BEST_PRACTICES (read 2026-12-19): "Licenses are available in 12 TB
#: increments to a maximum of 256 TB."
LICENCE_STEP_TB = 12
MAX_LICENCE_TB = 256
#: Most Dell allows with 0, 1, 2 and 3 enclosures. 96 and 256: BEST_PRACTICES
#: (read 2026-12-19). 144 and 192: GUIDE_515, not re-read; 192 also KB_219227.
MAX_USABLE_TB = (96, 144, 192, 256)
#: The smaller build. BEST_PRACTICES (read 2026-12-19): 24 TB, slots 0 to 13,
#: "slot 3 is empty", so 13 drives are fitted.
BASE_USABLE_TB = 24
#: BEST_PRACTICES (read 2026-12-19): "cloud tier @ 2:1".
CLOUD_PER_ACTIVE = 2
#: KB_219227 (summary, 2026-12-19): what the appliance's own page shows as
#: installed capacity with two enclosures, where the licence stops at 192.
UI_INSTALLED_TWO_ENCLOSURES_TB = 204

#: Slot numbers by job: GUIDE_515, not re-read. The counts agree with
#: BEST_PRACTICES (2 boot, 2 cache, 2 + 8 + 10 hard drives).
SLOT_ROLES: tuple[str, ...] = (
    ("boot",) * 2 + ("cache",) * 2 + ("internal",) * INTERNAL_HDDS
    + ("customer",) * FULL_HDDS
)
SECOND_CACHE_SLOT = 3
FIRST_EXPANSION_SLOT = SERVER_SLOTS - EXPANSION_HDDS
assert len(SLOT_ROLES) == SERVER_SLOTS


# --- what is fitted -----------------------------------------------------------


class Fitted(NamedTuple):
    """The drives in the box. ``customer_hdds`` counts the 12 TB drives that
    hold backups; the two internal ones and the SSDs are never counted."""

    customer_hdds: int = BASE_HDDS
    second_cache: bool = False
    enclosures: int = 0


BASE = Fitted()
FULL_SERVER = Fitted(FULL_HDDS, True, 0)


def raw_tb(f: Fitted) -> int:
    """Terabytes of drives that hold backups, before any protection."""
    return f.customer_hdds * SERVER_HDD_TB + f.enclosures * ENCLOSURE_HDDS * ENCLOSURE_HDD_TB


def cache_tb(f: Fitted) -> float:
    return CACHE_BASE_TB + (CACHE_SECOND_TB if f.second_cache else 0.0)


def drive_limit_tb(f: Fitted) -> int:
    """What the hard drives alone would allow. Dell describes two server
    builds, 8 and 18 customer drives, so anything short of 18 counts as 8.
    Enclosures go only on a full server."""
    if f.customer_hdds < BASE_HDDS:
        return 0
    if f.customer_hdds < FULL_HDDS:
        return BASE_USABLE_TB
    return MAX_USABLE_TB[f.enclosures]


def cache_limit_tb(f: Fitted) -> int:
    """What the cache allows: 24 TB until slot 3 is filled."""
    return MAX_LICENCE_TB if f.second_cache else CACHE_RULE_TB


def allowed_tb(f: Fitted) -> int:
    """The most that can be used and licensed on this hardware."""
    return min(drive_limit_tb(f), cache_limit_tb(f))


def idle_hdds(f: Fitted) -> int:
    """Customer drives in the server that add nothing to ``allowed_tb``."""
    if f.customer_hdds > BASE_HDDS and allowed_tb(f) <= BASE_USABLE_TB:
        return f.customer_hdds - BASE_HDDS
    return 0


def cache_gb_per_tb(f: Fitted, usable_tb: float) -> float:
    return 0.0 if usable_tb <= 0 else 1000 * cache_tb(f) / usable_tb


# --- the two counters that exist to be 0 ---------------------------------------


def licensed_above_fitted_tb(f: Fitted, licensed: int) -> int:
    """Terabytes licensed beyond what Dell allows for the hardware."""
    return max(0, licensed - allowed_tb(f))


def capacity_above_cache_tb(f: Fitted, licensed: int) -> int:
    """Terabytes in use beyond what the fitted cache covers."""
    return max(0, licensed - cache_limit_tb(f))


# --- the licence ladder ---------------------------------------------------------


def _ladder() -> tuple[int, ...]:
    """Steps of 12 TB that stop at 256 TB. 256 is not a multiple of 12
    (21 x 12 = 252 and 22 x 12 = 264), so one step has to be uneven. Dell
    makes it the last, 240 to 256 (GUIDE_515): 252 is not sold."""
    even = tuple(range(LICENCE_STEP_TB, MAX_LICENCE_TB - LICENCE_STEP_TB, LICENCE_STEP_TB))
    return (*even, MAX_LICENCE_TB)


LADDER = _ladder()
assert LADDER[-2:] == (240, 256)


def hardware_for(tb: int) -> Fitted:
    """The least hardware Dell describes that allows ``tb``."""
    if not 0 < tb <= MAX_LICENCE_TB:
        raise ValueError(tb)
    if tb <= BASE_USABLE_TB:
        return BASE
    for n, most in enumerate(MAX_USABLE_TB):
        if tb <= most:
            return Fitted(FULL_HDDS, True, n)
    raise AssertionError


def rung_for(wanted_tb: float) -> int:
    """The smallest licence that covers ``wanted_tb``."""
    return next(r for r in LADDER if r >= wanted_tb)


def steps_between(low: int, high: int) -> tuple[int, ...]:
    """The licences bought going from ``low`` to ``high``."""
    return tuple(r for r in LADDER if low < r <= high)


def last_step_tb(licensed: int) -> int:
    """How much the step that reached ``licensed`` added."""
    i = LADDER.index(licensed)
    return licensed - (LADDER[i - 1] if i else 0)
