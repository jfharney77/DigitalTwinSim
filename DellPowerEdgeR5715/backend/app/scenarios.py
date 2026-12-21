"""The six traces ``GET /api/backup`` serves, as scenario records.

The default is the catalog item's build: the processor and array StorageReview
tested for Dell, with one 25 GbE port instead of the test's 1 GbE. The others
each change one thing. Prose only; the numbers are engine.py's. Pure.
"""

from __future__ import annotations

from .clocks import clock
from .engine import AS_TESTED_ID, BIG_CPU_ID, BUILDS, DEFAULT_READER_ID, STORY_ID, TEN_GBE_ID, WIDE_STRIP_ID
from .leveling import L
from .models import ContrastLink, ScenarioInfo, SourceLink
from .product import (
    INFOHUB_URL,
    LARGEST,
    PBS_MAINTENANCE_URL,
    PRODUCT_URL_US,
    READ_ON,
    SMALLEST,
)

_DELL = SourceLink(label=f"Dell US product page: PowerEdge R5715 (configurator), read {READ_ON}", url=PRODUCT_URL_US)
_REPORT = SourceLink(
    label=f"StorageReview report on Dell InfoHub: R4715 and R5715 for SMB realities, read {READ_ON}", url=INFOHUB_URL)
_PBS = SourceLink(label=f"Proxmox Backup Server documentation: Maintenance, Verification, read {READ_ON}",
                  url=PBS_MAINTENANCE_URL)

_C = {sid: clock(b) for sid, b in BUILDS.items()}
_ESTIMATE = (
    "Every time on this page is an estimate. The server, its four processors and the tested array are from "
    "Dell's pages; the drive's speed and seeks, the datastore's size and the strip size are the twin's."
)


def _times(sid: str) -> str:
    c = _C[sid]
    return f"{c.ingest_minutes:g} min / {c.restore_hours_per_tb:g} h per TB / {c.verify_days:g} d"


STORY = ScenarioInfo(
    id=STORY_ID,
    name="A backup night on one 25 GbE port",
    summary=L(
        novice=(
            f"The server takes in a night's backups, gives one machine back and checks everything it holds. "
            f"The three jobs take about {_C[STORY_ID].ingest_minutes:g} minutes, {_C[STORY_ID].restore_hours_per_tb:g} "
            f"hours and {_C[STORY_ID].verify_days:g} days, and the hard drives decide all three."
        ),
        plain=(
            f"One night's ingest, one restore and a full verify on the 8-core build with one 25 GbE port: "
            f"about {_C[STORY_ID].ingest_minutes:g} minutes, {_C[STORY_ID].restore_hours_per_tb:g} hours a "
            f"terabyte and {_C[STORY_ID].verify_days:g} days."
        ),
        standard=(
            f"EPYC 9015, twelve 20 TB drives in RAID 6 with 64 KiB strips, one 25 GbE port, 16 verify read "
            f"threads: {_times(STORY_ID)}. The disks bind all three and the processor none."
        ),
        technical=f"9015, 12 x 20 TB R6, 64 KiB, 1 x 25 GbE, 16 readers: {_times(STORY_ID)}; disks bind all three.",
        expert=f"9015 / 64 KiB / 25 GbE / 16 readers: {_times(STORY_ID)}.",
    ),
    hero_metric="stages the processor limits",
    basis=_ESTIMATE + " StorageReview's own run used a 1 GbE link; this story assumes the 25 GbE card it recommends.",
    sources=[_DELL, _REPORT, _PBS],
)

AS_TESTED = ScenarioInfo(
    id=AS_TESTED_ID,
    name="As tested: a 1 GbE link",
    summary=L(
        novice=(
            f"The published test of this server ran over a slow 1 gigabit network cable. With that cable the "
            f"night's backups take {_C[AS_TESTED_ID].ingest_minutes / 60:.2f} hours, not minutes, because the "
            f"drives are waiting for data to arrive. Checking the stored data is unchanged: it uses no network."
        ),
        plain=(
            f"StorageReview's test system had a 1 GbE connection. On it the link, not the drives, limits "
            f"ingest ({_C[AS_TESTED_ID].ingest_minutes / 60:.2f} hours) and restore "
            f"({_C[AS_TESTED_ID].restore_hours_per_tb:g} hours a terabyte). Verify is local and does not change."
        ),
        standard=(
            f"The story on the 1 GbE link StorageReview's test used: {_times(AS_TESTED_ID)}. The link binds "
            f"ingest and restore; verify is local and stays seek-bound."
        ),
        technical=f"1 x 1 GbE: {_times(AS_TESTED_ID)}; network binds ingest and restore, disks-seek binds verify.",
        expert=f"1 GbE: {_times(AS_TESTED_ID)}.",
    ),
    hero_metric="stages the processor limits",
    basis=(
        _ESTIMATE + " The report says backup and restore were limited by the system's 1GbE connection and "
        "publishes no rate; 94% of line rate is the twin's figure."
    ),
    sources=[_REPORT, _DELL],
)

TEN_GBE = ScenarioInfo(
    id=TEN_GBE_ID,
    name="One 10 GbE port",
    summary=L(
        novice=(
            f"The same night on a 10 gigabit network card, the usual one in a small office. Now the cable "
            f"brings data more slowly than the drives can write it, so taking in the night's backups takes "
            f"{_C[TEN_GBE_ID].ingest_minutes:g} minutes. Restores and checks are no slower: the drives' arms "
            f"were already the limit there."
        ),
        plain=(
            f"On one 10 GbE port the link limits ingest ({_C[TEN_GBE_ID].ingest_minutes:g} minutes for "
            f"1.5 TB). Restore and verify stay seek-bound and do not change."
        ),
        standard=(
            f"The story on one 10 GbE port: {_times(TEN_GBE_ID)}. The link binds ingest; restore stays "
            f"seek-bound because {_C[TEN_GBE_ID].restore_mbs:g} MB/s of chunk reads is far below what the link carries."
        ),
        technical=f"1 x 10 GbE: {_times(TEN_GBE_ID)}; network binds ingest only.",
        expert=f"10 GbE: {_times(TEN_GBE_ID)}.",
    ),
    hero_metric="stages the processor limits",
    basis=_ESTIMATE + " Dell's page lists 10 GbE OCP cards; 94% of line rate is the twin's figure.",
    sources=[_DELL, _REPORT],
)

DEFAULT_READER = ScenarioInfo(
    id=DEFAULT_READER_ID,
    name="Verify with Proxmox's default of one read thread",
    summary=L(
        novice=(
            f"The backup software starts with one thread reading the drives during a check, and lets you "
            f"raise it to 32. With one, the drives only ever have one chunk to fetch, and the full check "
            f"takes {_C[DEFAULT_READER_ID].verify_days:g} days in place of {_C[STORY_ID].verify_days:g}."
        ),
        plain=(
            f"Proxmox Backup Server's verify job defaults to one read thread. With it the full verify takes "
            f"{_C[DEFAULT_READER_ID].verify_days:g} days against {_C[STORY_ID].verify_days:g} with sixteen."
        ),
        standard=(
            f"The story with read-threads at Proxmox's default of 1: {_times(DEFAULT_READER_ID)}. One chunk "
            f"outstanding leaves most of the twelve heads idle."
        ),
        technical=f"read-threads 1: verify {_C[DEFAULT_READER_ID].verify_mbs:g} MB/s, {_C[DEFAULT_READER_ID].verify_days:g} d.",
        expert=f"1 reader: {_C[DEFAULT_READER_ID].verify_days:g} d.",
    ),
    hero_metric="stages the processor limits",
    basis=_ESTIMATE + " The default of 1 reader and 4 verify threads, and the range of 1 to 32, are Proxmox's documentation.",
    sources=[_PBS, _REPORT],
)

WIDE_STRIP = ScenarioInfo(
    id=WIDE_STRIP_ID,
    name="1 MiB strips on the controller",
    summary=L(
        novice=(
            f"The drive controller cuts data into strips and deals them across the drives. With big strips a "
            f"chunk sits on two or three drives, not all twelve, so fewer arms have to move for each one. "
            f"In the model that brings the full check down to {_C[WIDE_STRIP_ID].verify_days:g} days and a "
            f"restore to {_C[WIDE_STRIP_ID].restore_hours_per_tb:g} hours a terabyte."
        ),
        plain=(
            f"With 1 MiB strips a 2 MiB chunk touches a few drives and not all twelve. The model gives "
            f"{_C[WIDE_STRIP_ID].restore_hours_per_tb:g} hours a terabyte to restore and "
            f"{_C[WIDE_STRIP_ID].verify_days:g} days to verify."
        ),
        standard=(
            f"The story with 1 MiB strips: {_times(WIDE_STRIP_ID)}. A chunk forks into fewer parts, so each "
            f"reader waits on fewer heads and more chunks are served at once."
        ),
        technical=f"1 MiB strips: restore {_C[WIDE_STRIP_ID].restore_mbs:g} MB/s, verify {_C[WIDE_STRIP_ID].verify_mbs:g} MB/s; {_times(WIDE_STRIP_ID)}.",
        expert=f"1 MiB strips: {_times(WIDE_STRIP_ID)}.",
    ),
    hero_metric="stages the processor limits",
    basis=(
        _ESTIMATE + " Which strip sizes the PERC H965i offers was not read (Dell's support site returns 403); "
        "64 KiB, 256 KiB and 1 MiB are model inputs."
    ),
    sources=[_REPORT, _DELL],
)

BIG_CPU = ScenarioInfo(
    id=BIG_CPU_ID,
    name="The 32-core EPYC 9335 in the socket",
    summary=L(
        novice=(
            f"The same night with Dell's biggest processor for this server: {LARGEST.cores} cores where the "
            f"story has {SMALLEST.cores}. It costs ${LARGEST.price_delta_usd:,.2f} more on Dell's page. All "
            f"three jobs take exactly as long as before, because the drives were what everyone was waiting for."
        ),
        plain=(
            f"The story with the {LARGEST.cores}-core {LARGEST.model} (+${LARGEST.price_delta_usd:,.2f} on "
            f"Dell's page, {LARGEST.tdp_w} W against {SMALLEST.tdp_w} W). None of the three times changes."
        ),
        standard=(
            f"The story with the {LARGEST.model}: {_times(BIG_CPU_ID)}, identical to the {SMALLEST.model}'s. "
            f"The difference is ${LARGEST.price_delta_usd:,.2f} and {LARGEST.tdp_w - SMALLEST.tdp_w} W of rated power."
        ),
        technical=f"{LARGEST.model}: {_times(BIG_CPU_ID)} (unchanged); +${LARGEST.price_delta_usd:,.2f}, +{LARGEST.tdp_w - SMALLEST.tdp_w} W TDP.",
        expert=f"9335: times unchanged; +${LARGEST.price_delta_usd:,.2f}.",
    ),
    hero_metric="stages the processor limits",
    basis=(
        _ESTIMATE + f" Cores, TDP and the price difference are Dell's US page, read {READ_ON}. StorageReview "
        "tested the R5715 with the EPYC 9015 only."
    ),
    sources=[_DELL, _REPORT],
)

SCENARIOS = [STORY, AS_TESTED, TEN_GBE, DEFAULT_READER, WIDE_STRIP, BIG_CPU]
SCENARIO_BY_ID = {s.id: s for s in SCENARIOS}

#: Sibling twins whose lesson sits beside this one. Ports are checked against ports.json in the tests.
CONTRAST = [
    ContrastLink(
        twin="DellPowerEdgeR7725xd", title="Dell PowerEdge R7725xd", frontend_port=5319,
        note="A 2U storage server on NVMe, where the drives outrun the network: the opposite order of limits.",
    ),
    ContrastLink(
        twin="PhysicsME5", title="PhysicsME5", frontend_port=5214,
        note="Hard drives behind array controllers, and the drive positioning model these restore and verify rates come from.",
    ),
    ContrastLink(
        twin="DellPowerEdgeR7715", title="Dell PowerEdge R7715", frontend_port=5334,
        note="The same socket in a larger 2U server, where a per-core software licence picks the processor.",
    ),
]
