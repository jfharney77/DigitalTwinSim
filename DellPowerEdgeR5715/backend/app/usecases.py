"""Two backup targets built from the catalog, each a scenario the engine plays.

Outcomes are the engine's own figures for the scenario's build; the sites are
invented and say so. Pure data.
"""

from __future__ import annotations

from .clocks import clock
from .engine import BUILDS, STORY_ID, TEN_GBE_ID
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

#: Use case id -> the scenario whose trace it is.
SCENARIO_OF = {"small-business-10gbe": TEN_GBE_ID, "branch-office-25gbe": STORY_ID}


def _outcomes(uc: str) -> list[Stat]:
    c = clock(BUILDS[SCENARIO_OF[uc]])
    return [
        Stat(label="Night's 1.5 TB ingest (estimate)", value=f"{c.ingest_minutes:g} minutes, set by {c.binding['ingest']}"),
        Stat(label="Restore (estimate)", value=f"{c.restore_hours_per_tb:g} hours a terabyte, set by {c.binding['restore']}"),
        Stat(label="Verify of 140 TB (estimate)", value=f"{c.verify_days:g} days, set by {c.binding['verify']}"),
        Stat(label="Processor at its busiest (estimate)", value=f"{c.cpu_peak_cores:g} of {c.cores} cores"),
        Stat(label="Stages the processor limits", value=str(c.cpu_bound_stages)),
    ]


_T = clock(BUILDS[TEN_GBE_ID])
_S = clock(BUILDS[STORY_ID])

USE_CASES = [
    UseCase(
        id="small-business-10gbe",
        title="A small business's backup target on 10 GbE",
        summary=L(
            novice=f"An office with a 10 gigabit network. The network sets how long the nightly backup takes, {_T.ingest_minutes:g} minutes, and the drives set everything else.",
            plain=f"On one 10 GbE port the link limits ingest ({_T.ingest_minutes:g} minutes); restore and verify are still seek-bound.",
            standard=f"One 10 GbE port: ingest {_T.ingest_minutes:g} minutes (network), restore {_T.restore_hours_per_tb:g} hours a terabyte and verify {_T.verify_days:g} days (seeks).",
            technical=f"1 x 10 GbE: {_T.ingest_minutes:g} min (network) / {_T.restore_hours_per_tb:g} h per TB / {_T.verify_days:g} d (disks-seek).",
            expert=f"10 GbE: {_T.ingest_minutes:g} min / {_T.restore_hours_per_tb:g} h / {_T.verify_days:g} d.",
        ),
        narrative=[
            L(
                novice="An invented office of a few dozen people backs up its virtual machines every night to one server in a cupboard.",
                standard="An illustrative site: a few hypervisor hosts backing up nightly to one R5715 over the office's 10 GbE switch.",
                expert="Illustrative SMB, 10 GbE.",
            ),
            L(
                novice="Ten gigabits is less than the twelve drives can write, so for the nightly backup the drives wait for the cable. It still finishes in well under an hour.",
                standard="The link carries less than the array streams, so ingest is network-bound and the array runs part-loaded.",
                expert="Ingest net-bound.",
            ),
            L(
                novice="Getting a machine back, and checking the store, are no faster or slower than on a quicker network: the drives' arms are the limit.",
                standard="Restore and verify are seek-bound far below the link's rate, so a faster card would change neither.",
                expert="Restore, verify seek-bound.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="9015", qty=1, rationale="The smallest option; no stage is limited by the processor."),
            UseCaseItem(category_id="drives", option_id="hdd-20", qty=12, rationale="The tested array: twelve drives in RAID 6."),
            UseCaseItem(category_id="controller", option_id="h965i", qty=1, rationale="A hardware RAID 6 controller; the report does not say which one it used."),
            UseCaseItem(category_id="controller", option_id="boss-n1", qty=1, rationale="Boot from the BOSS card so all twelve bays hold backups."),
            UseCaseItem(category_id="network", option_id="ocp-10g", qty=1, rationale="Matches the office switch."),
        ],
        outcomes=_outcomes("small-business-10gbe"),
        scenario=TEN_GBE_ID,
    ),
    UseCase(
        id="branch-office-25gbe",
        title="A branch office's backup target on 25 GbE",
        summary=L(
            novice=f"A branch with a 25 gigabit network. Now the drives are the limit in all three jobs, and the nightly backup takes {_S.ingest_minutes:g} minutes.",
            plain=f"On one 25 GbE port the drives limit all three jobs: {_S.ingest_minutes:g} minutes, {_S.restore_hours_per_tb:g} hours a terabyte, {_S.verify_days:g} days.",
            standard=f"One 25 GbE port: ingest {_S.ingest_minutes:g} minutes (streaming), restore {_S.restore_hours_per_tb:g} hours a terabyte and verify {_S.verify_days:g} days (seeks).",
            technical=f"1 x 25 GbE: {_S.ingest_minutes:g} min (disks-sequential) / {_S.restore_hours_per_tb:g} h per TB / {_S.verify_days:g} d (disks-seek).",
            expert=f"25 GbE: {_S.ingest_minutes:g} min / {_S.restore_hours_per_tb:g} h / {_S.verify_days:g} d.",
        ),
        narrative=[
            L(
                novice="An invented branch office sends its nightly backups to one server over a fast 25 gigabit link.",
                standard="An illustrative site: a branch's hypervisor cluster backing up to one R5715 over 25 GbE.",
                expert="Illustrative branch, 25 GbE.",
            ),
            L(
                novice="The cable can now bring more than the drives can write, so the drives set the pace even for the nightly backup.",
                standard="The link outruns the array, so ingest runs at the ten data drives' streaming rate.",
                expert="Ingest seq-bound.",
            ),
            L(
                novice="The weekly check is the job to plan around. It takes most of a week, and it grows as the store fills.",
                standard="Verify is the clock to plan for: it scales with stored terabytes and with the number of read threads.",
                expert="Verify scales with TB.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="9015", qty=1, rationale="The smallest option; it peaks below its eight cores during ingest."),
            UseCaseItem(category_id="drives", option_id="hdd-20", qty=12, rationale="The tested array: twelve drives in RAID 6."),
            UseCaseItem(category_id="controller", option_id="h965i", qty=1, rationale="A hardware RAID 6 controller."),
            UseCaseItem(category_id="controller", option_id="boss-n1", qty=1, rationale="Boot from the BOSS card."),
            UseCaseItem(category_id="network", option_id="ocp-25g", qty=1, rationale="One port carries more than the array can write."),
        ],
        outcomes=_outcomes("branch-office-25gbe"),
        scenario=STORY_ID,
    ),
]
