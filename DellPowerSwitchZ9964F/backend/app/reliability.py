"""Part counts read as failures (TI-063).

The trace counts switches and link ends as cost. They are also the things
that break, and a leaf switch is a blast radius: every endpoint behind it.
This module turns the engine's counts into failures per week and endpoints
cut off per failure.

Neither MTBF (mean time between failures) is a published figure. Dell's spec
sheets for this switch could not be read (HTTP 403), so both rates and the
replacement time are estimates, and the answer says so. Two results do not
depend on them:

* failures of one kind of part arrive in proportion to how many there are;
* with one rate per switch, leaf failures strand
  ``endpoints * 8760 * repair / mtbf`` endpoint-hours a year whatever the
  radix, in pieces of ``radix / 2`` endpoints.

Two bounds are served for the whole-fabric job. One counts every failed part
as stopping it. The other counts only failures that cut an endpoint off (a
leaf switch, or a link end on an endpoint's own link), because a non-blocking
fabric has other paths round a failed spine or leaf-to-spine link.

Pure: arithmetic only, no IO, no clock.
"""

from __future__ import annotations

from .engine import (
    BUILD_OUT,
    CF_RADIX,
    CF_SWITCH_TBPS,
    LINK_GBPS,
    SWITCH_TBPS,
    optics_needed,
    radix_for,
    switches_needed,
    tiers_needed,
)
from .leveling import L
from .models import ReliabilityDesign, ReliabilityResponse

ENDPOINTS = BUILD_OUT[-1]

#: Estimates. Not published by Dell or Broadcom in anything read here.
SWITCH_MTBF_HOURS = 200_000
LINK_END_MTBF_HOURS = 5_000_000
REPAIR_HOURS = 4

SWITCH_MTBF_CHOICES = [50_000, 100_000, 200_000, 300_000, 500_000, 1_000_000]
LINK_END_MTBF_CHOICES = [
    500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000, 20_000_000, 50_000_000,
]

HOURS_PER_DAY = 24
DAYS_PER_WEEK = 7
HOURS_PER_YEAR = 8_760


def endpoints_per_leaf(radix: int) -> int:
    """A non-blocking leaf spends half its ports down."""
    return radix // 2


def leaf_count(radix: int, endpoints: int) -> int:
    return -(-endpoints // endpoints_per_leaf(radix))


def interrupts_per_day(
    switches: int, link_ends: int, mtbf_switch: float, mtbf_end: float
) -> float:
    """Expected failures a day, every one counted."""
    return switches * HOURS_PER_DAY / mtbf_switch + link_ends * HOURS_PER_DAY / mtbf_end


def stranded_endpoint_hours_per_year(
    radix: int, endpoints: int, mtbf_switch: float, repair_hours: float
) -> float:
    """Endpoint-hours cut off by leaf failures: failures a year, times the
    endpoints behind one leaf, times the time to replace it."""
    failures = leaf_count(radix, endpoints) * HOURS_PER_YEAR / mtbf_switch
    return failures * endpoints_per_leaf(radix) * repair_hours


def design(
    design_id: str,
    label: str,
    radix: int,
    endpoints: int = ENDPOINTS,
    mtbf_switch: float = SWITCH_MTBF_HOURS,
    mtbf_end: float = LINK_END_MTBF_HOURS,
    repair_hours: float = REPAIR_HOURS,
) -> ReliabilityDesign:
    tiers = tiers_needed(radix, endpoints)
    switches = switches_needed(radix, tiers, endpoints)
    link_ends = optics_needed(tiers, endpoints)
    leaves = leaf_count(radix, endpoints)
    access = optics_needed(1, endpoints)
    week = DAYS_PER_WEEK
    return ReliabilityDesign(
        id=design_id,
        label=label,
        radix=radix,
        tiers=tiers,
        switches=switches,
        link_ends=link_ends,
        endpoints_per_leaf=endpoints_per_leaf(radix),
        leaves=leaves,
        access_link_ends=access,
        top_switches=-(-endpoints // radix),
        hours_per_switch_failure=mtbf_switch / switches,
        hours_per_link_end_failure=mtbf_end / link_ends,
        interrupts_per_week=week
        * interrupts_per_day(switches, link_ends, mtbf_switch, mtbf_end),
        cutting_interrupts_per_week=week
        * interrupts_per_day(leaves, access, mtbf_switch, mtbf_end),
        stranded_endpoint_hours_per_year=stranded_endpoint_hours_per_year(
            radix, endpoints, mtbf_switch, repair_hours
        ),
    )


_FINDING = L(
    standard=(
        "A job that spans the whole fabric sees fewer failures on two tiers, "
        "because there are fewer parts: switch failures arrive 3.3 times as "
        "often on three tiers and link-end failures 1.5 times as often, and no "
        "choice of MTBF moves either ratio. A job that fits behind one leaf "
        "sees the other side. Leaf failures cut off the same endpoint-hours a "
        "year on both designs, in half as many pieces here, each twice as large."
    ),
    novice=(
        "Every switch and every cable end can break, so counting parts also "
        "counts chances of something breaking. If one training job uses the "
        "whole network, the design with fewer parts is interrupted less often. "
        "But here each bottom-row switch (a leaf) holds 256 network ports "
        "instead of 128, so when one leaf dies twice as many are cut off at "
        "once. It happens half as often, so over a year the total time lost "
        "to dead leaves is the same for both designs."
    ),
    expert=(
        "Spanning job: rate scales with part count (switches 3.33x, link ends "
        "1.5x for 3 vs 2 tiers), MTBF-independent. Leaf-local: equal "
        "endpoint-hours, half the events, twice the radius."
    ),
)

_ASSUMPTIONS = [
    L(
        standard=(
            "Both switch MTBF and link-end MTBF (mean time between failures) "
            "are estimates, not published figures, and so is the 4-hour "
            "replacement time."
        ),
        novice=(
            "MTBF means the average running time between failures. Neither "
            "figure here is published: both are our estimates, as is the 4 "
            "hours to swap in a replacement."
        ),
        expert="Switch MTBF, link-end MTBF and 4 h MTTR are all estimates.",
    ),
    L(
        standard=(
            "Both designs are given the same rate per switch. A 102.4 Tb/s "
            "chip draws more power than a 51.2 Tb/s one and may fail more "
            "often, which would shrink the advantage."
        ),
        novice=(
            "We assume the bigger switch breaks no more often than the smaller "
            "one. It runs a more powerful, hotter chip, so it might, and then "
            "its lead would be smaller."
        ),
        expert="Equal per-switch rate assumed; a hotter TH6 box may do worse.",
    ),
    L(
        standard=(
            "A failed spine does not cut any endpoint off: with 256 spines here "
            "it removes 1 of 256 paths between two leaves, which is lost "
            "bandwidth. The upper figure counts it as stopping the job anyway; "
            "the lower figure leaves it out, with every link above the leaves."
        ),
        novice=(
            "If a top-row switch (a spine) dies, traffic goes round it through "
            "one of the others, so the network is slightly slower, not broken. "
            "Whether a running job survives that depends on its software, so "
            "two figures are shown: one where any failure stops the job, and "
            "one where only a failure that disconnects something does."
        ),
        expert=(
            "Spine loss: 1/256 paths, bandwidth only. Upper bound counts all "
            "parts; lower bound leaves plus access link ends."
        ),
    ),
    L(
        standard=(
            "Link ends are counted one per 200 Gb/s link. A real 1.6T module "
            "carries eight, so one module failure takes several at once and "
            "the absolute rate differs, as optics counts do. Each endpoint is "
            "assumed to hang off one leaf."
        ),
        novice=(
            "We count one breakable end for each end of each connection. Real "
            "plug-in modules carry eight connections, so one broken module "
            "takes eight together: fewer, bigger failures than shown. We also "
            "assume each network port plugs into just one leaf."
        ),
        expert=(
            "Per-200G-link ends, not per 1.6T module; single-homed endpoints."
        ),
    ),
]


def reliability() -> ReliabilityResponse:
    radix = radix_for(SWITCH_TBPS, LINK_GBPS)
    cf_radix = radix_for(CF_SWITCH_TBPS, LINK_GBPS)
    assert cf_radix == CF_RADIX
    return ReliabilityResponse(
        endpoints=ENDPOINTS,
        switch_mtbf_hours=SWITCH_MTBF_HOURS,
        link_end_mtbf_hours=LINK_END_MTBF_HOURS,
        repair_hours=REPAIR_HOURS,
        switch_mtbf_choices=SWITCH_MTBF_CHOICES,
        link_end_mtbf_choices=LINK_END_MTBF_CHOICES,
        designs=[
            design("two-tier", "Two tiers (512 ports)", radix),
            design("three-tier", "Three tiers (256 ports)", cf_radix),
        ],
        highlight_regions=["leaf-l1", "pod-p1"],
        finding=_FINDING,
        assumptions=_ASSUMPTIONS,
    )


RELIABILITY = reliability()
