"""Drive failure tolerance: what one or two failures costs in capacity (TI-139).

The power-on trace assembles the pool (step 9). One thing is decided there and
not revisited: whether the appliance survives one drive failure or two. The
price of the second depends on how many drives the appliance starts with,
because the stripe width is picked from that count.

    spare   = ceil(drives / set)          set = 25 (single), 50 (double)
    usable  = (drives - spare) / drives * k / (k + p)

``k`` is the data slices in a stripe and ``p`` the parity slices. A width is
legal from ``k + p`` drives plus the spare. The share is computed with exact
fractions and excludes metadata, data reduction and drive formatting, so it
will not match Dell's sizer.

A row means an appliance *initialized* with that many drives. Adding drives
later is not modelled: the sources read say widths did not change on
expansion, and later releases are reported to mix widths.

Where the table comes from, rule by rule, is in ``RULES[...].basis``. No rate
or capacity here is measured. Same purity rule as the engine: no FastAPI, no
IO, no timers, no randomness.
"""

from __future__ import annotations

from fractions import Fraction

from .leveling import L
from .models import (
    ResiliencyChoice,
    ResiliencyResponse,
    ResiliencyRow,
    ResiliencyRule,
    SourceLink,
)

SINGLE, DOUBLE = 1, 2

# (tolerance, fewest drives, data slices, parity slices, basis)
_TABLE: tuple[tuple[int, int, int, int, str], ...] = (
    (SINGLE, 6, 4, 1,
     "Width read in a third-party explainer. The minimum of 6 is unconfirmed: "
     "seen only in a search summary of Dell's planning guide."),
    (SINGLE, 10, 8, 1,
     "Width read in a third-party explainer; ten drives read in Dell's Best "
     "Practices Guide (H18241.4), as its advice for the most capacity."),
    (DOUBLE, 7, 4, 2,
     "Read in a third-party summary of PowerStoreOS 2.0: seven drives, four "
     "data, two parity, one spare."),
    (DOUBLE, 11, 8, 2,
     "Unconfirmed: the width and its minimum of 11 were seen only in a search "
     "summary of a document that was not opened."),
    (DOUBLE, 19, 16, 2,
     "Read in a third-party summary (16+2 at 19 drives); Dell's Best "
     "Practices Guide (H18241.4) advises nineteen for double tolerance."),
)

# Drives per resiliency set; each set reserves one drive's worth of spare.
SET_SIZE = {SINGLE: 25, DOUBLE: 50}
# 25 front slots less four NVRAM drives.
MAX_DRIVES = 21
MIN_DRIVES = {t: min(r[1] for r in _TABLE if r[0] == t) for t in SET_SIZE}
DEFAULT_DRIVES = MAX_DRIVES
DEFAULT_TOLERANCE = SINGLE

_NAMES = {SINGLE: "single", DOUBLE: "double"}


class IllegalChoice(ValueError):
    """A drive count and tolerance the appliance cannot be initialized with.
    The message names the rule."""


def spare_drives(drives: int, tolerance: int) -> int:
    return -(-drives // SET_SIZE[tolerance])


def stripe_width(drives: int, tolerance: int) -> tuple[int, int]:
    """(data, parity) for an appliance initialized with ``drives`` drives."""
    if tolerance not in SET_SIZE:
        raise IllegalChoice(
            f"Tolerance rule: a PowerStore appliance tolerates 1 or 2 drive "
            f"failures, not {tolerance}."
        )
    if drives > MAX_DRIVES:
        raise IllegalChoice(
            f"Slot rule: 25 front slots less four NVRAM drives leave "
            f"{MAX_DRIVES} data drives; {drives} is beyond this planner."
        )
    if drives < MIN_DRIVES[tolerance]:
        raise IllegalChoice(
            f"Minimum drive rule: {_NAMES[tolerance]} drive failure tolerance "
            f"needs at least {MIN_DRIVES[tolerance]} drives, not {drives}."
        )
    k, p = max(
        (r[2:4] for r in _TABLE if r[0] == tolerance and drives >= r[1]),
        key=lambda width: width[0],
    )
    return k, p


def usable_share(drives: int, tolerance: int) -> Fraction:
    k, p = stripe_width(drives, tolerance)
    spare = spare_drives(drives, tolerance)
    return Fraction(drives - spare, drives) * Fraction(k, k + p)


def choice(drives: int, tolerance: int) -> ResiliencyChoice:
    k, p = stripe_width(drives, tolerance)
    share = usable_share(drives, tolerance)
    return ResiliencyChoice(
        tolerance=tolerance,
        data=k,
        parity=p,
        width=f"{k}+{p}",
        spare_drives=spare_drives(drives, tolerance),
        parity_efficiency=float(Fraction(k, k + p)),
        usable_share=float(share),
        usable_drives=float(share * drives),
    )


def row(drives: int) -> ResiliencyRow:
    single = choice(drives, SINGLE)
    double = choice(drives, DOUBLE) if drives >= MIN_DRIVES[DOUBLE] else None
    cost = None
    if double is not None:
        cost = float(
            (usable_share(drives, SINGLE) - usable_share(drives, DOUBLE)) * drives
        )
    return ResiliencyRow(
        drives=drives, single=single, double=double, second_failure_cost_drives=cost
    )


def _explain() -> list[str]:
    return [
        L(
            standard=(
                "When the appliance is initialized it is told how many drive "
                "failures to survive: one or two. The stripe width, meaning how "
                "many data slices share each set of parity slices, follows from "
                "that choice and the number of drives present at the time."
            ),
            novice=(
                "Before the array stores anything, someone has to decide how "
                "many broken drives it must be able to lose without losing "
                "data: one, or two. To do that the array writes extra "
                "'parity' information next to the real data, and parity takes "
                "up room. How much room depends on how many drives there are "
                "on the day the array is set up."
            ),
            expert="Tolerance (1 or 2) is set at initialization; width follows drive count.",
        ),
        L(
            standard=(
                "With few drives the second parity slice costs capacity. From "
                "19 drives the double-tolerance stripe can be 16+2, which "
                "carries the same share of parity as 8+1, so surviving a "
                "second failure costs no usable capacity."
            ),
            novice=(
                "With only a few drives, protecting against a second broken "
                "drive leaves less room for your data. With 19 drives or more "
                "the array can use a wider pattern: 16 pieces of data and 2 of "
                "parity. That is the same proportion as 8 pieces and 1, so the "
                "protection against a second failure no longer costs any room."
            ),
            expert="16+2 from 19 drives matches 8+1 efficiency: second failure free.",
        ),
    ]


def resiliency(drives: int, tolerance: int) -> ResiliencyResponse:
    """The planner's answer: the chosen combination and the whole table.
    Raises ``IllegalChoice`` for a combination the appliance cannot take."""
    selected = choice(drives, tolerance)
    return ResiliencyResponse(
        title="One drive failure or two",
        explain=_explain(),
        note=L(
            standard=(
                "The tolerance level is chosen when the appliance is "
                "initialized. Changing it later means wiping the appliance and "
                "starting again."
            ),
            novice=(
                "You pick this once, while the array is being set up for the "
                "first time. To change your mind later you would have to erase "
                "the whole array and start over."
            ),
            expert="Fixed at initialization; changing it means a wipe.",
        ),
        excluded=L(
            standard=(
                "Usable share is counted before metadata, data reduction and "
                "drive formatting, so it will not match Dell's sizer. Each row "
                "is an appliance initialized with that many drives; later "
                "expansion is not modelled. The table stops at 21 data drives, "
                "what 25 slots leave beside four NVRAM drives. QLC (Q) models "
                "are reported to require double tolerance and are not modelled."
            ),
            novice=(
                "These percentages are a simplified count. The real array also "
                "keeps room for its own records, and it shrinks your data "
                "before storing it, and neither is counted here. Each line "
                "describes an array set up with that many drives from the "
                "start, not one that had drives added later. The table stops "
                "at 21 drives, and it leaves out the Q models, which use a "
                "different kind of flash and are reported to always protect "
                "against two failures."
            ),
            expert=(
                "Excludes metadata, DRR, formatting, expansion and QLC (reported "
                "DFT 2 only). Initial population, 21 data slots."
            ),
        ),
        disagreement=L(
            standard=(
                "One published test (ESG, 2022) says the two choices give the "
                "same usable capacity in a resiliency group of 18 drives or "
                "more. This table reaches that point at 19 drives, one of them "
                "spare."
            ),
            novice=(
                "An outside test lab reported in 2022 that the two choices give "
                "the same room from 18 drives. This table says 19, because it "
                "counts the one drive's worth of spare space as well."
            ),
            expert="ESG 2022 puts parity of capacity at 18+ in a group; here 19 incl. spare.",
        ),
        drives=drives,
        tolerance=tolerance,
        selected=selected,
        rows=[row(n) for n in range(MIN_DRIVES[SINGLE], MAX_DRIVES + 1)],
        min_drives_single=MIN_DRIVES[SINGLE],
        min_drives_double=MIN_DRIVES[DOUBLE],
        max_drives=MAX_DRIVES,
        rules=[
            ResiliencyRule(
                tolerance=t, min_drives=n, width=f"{k}+{p}", basis=basis
            )
            for t, n, k, p, basis in _TABLE
        ],
        sources=list(SOURCES),
    )


SOURCES: tuple[SourceLink, ...] = (
    SourceLink(
        label="Dell PowerStore Best Practices Guide, H18241.4 (mirror)",
        url="https://media.bitpipe.com/io_16x/io_162196/item_2562605/h18241-dell-powerstore-best-practices-guide.pdf",
    ),
    SourceLink(
        label="Dell EMC PowerStore: Clustering and High Availability, H18157, September 2020 (mirror)",
        url="https://manuals.plus/m/64c0e76168cc18a4f3201572b44cf19ebad46a835a02e359b8b7853e70f77a35.pdf",
    ),
    SourceLink(
        label="ESG Technical Validation: Dell PowerStore, February 2022",
        url="https://media.bitpipe.com/io_16x/io_164039/item_2602307/esg-technical-validation-dell-powerstore.pdf",
    ),
    SourceLink(
        label="Third-party summary of PowerStoreOS 2.0 drive failure tolerance",
        url="https://www.rickgouin.com/new-dell-powerstore-os-2-0-really-is-future-ready/",
    ),
    SourceLink(
        label="Third-party explainer of 4+1 and 8+1 stripes",
        url="https://alihamedi.com/sample-page/",
    ),
)
