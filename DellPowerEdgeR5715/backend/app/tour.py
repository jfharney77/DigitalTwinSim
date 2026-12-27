"""The narrated tour of the Dell PowerEdge R5715: pure data.

Seven beats over the block map, pinned to the story trace: the box and its
twelve drives, the night's ingest at the drives' streaming rate, the restore
that has to seek, the verify starting (with the tour's one question), the
processor waiting for the disks (the signature beat, ``the-disks-set-the-clock``,
whose ``trace_cursor`` is the mid-verify step), the week the verify takes, and
the four processors giving the same three times. Every number is read from
``simulate()`` here. Pure (AST-checked).

Layers: 0 the power supplies; 1 everything else.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .clocks import DISKS_SEQUENTIAL_MBS
from .engine import SIGNATURE_STEP, simulate
from .leveling import L
from .models import ServerAnatomy
from .product import LARGEST, SMALLEST

SIGNATURE_STEP_ID = "the-disks-set-the-clock"


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: (0 if r.kind == "power" else 1) for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    t = simulate()
    c = t[0].clock
    waiting = t[SIGNATURE_STEP]
    assert waiting.phase == "verify"
    slower = DISKS_SEQUENTIAL_MBS / c.restore_mbs

    steps = [
        TourStep(
            id="a-box-of-twelve-drives",
            title="A box of twelve drives",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R5715, seen from above as a map of its parts, with the front "
                    "on the left. Twelve big hard drives fill the front. Behind them sit a row of fans, the "
                    "card that runs the drives, and one processor between two banks of memory. A published "
                    f"test used this server as a backup box holding {c.usable_tb:g} terabytes. This tour "
                    "asks one question: what decides how long its jobs take?"
                ),
                standard=(
                    "The R5715 as a plan view, front on the left: twelve 3.5-inch bays, the fan row, the "
                    "PERC, one EPYC 9005 socket between two DIMM banks, slots and power at the rear. "
                    f"StorageReview tested it as a backup target with twelve 20 TB drives in RAID 6, "
                    f"{c.usable_tb:g} TB of data capacity."
                ),
                expert=f"R5715 plan view: 12 LFF R6, {c.usable_tb:g} TB, 1S EPYC 9005.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=0,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-night-in-twelve-minutes",
            title="A night's backups, written in order",
            script=L(
                novice=(
                    f"Every night other computers send their new backup data here, {c.nightly_tb:g} terabytes "
                    f"in this story. It is written one piece after the next, so the arm inside each drive "
                    f"hardly moves and the drives run flat out. The whole night's data lands in about "
                    f"{c.ingest_minutes:g} minutes. That speed is this twin's estimate of the drives, not a "
                    f"figure from Dell."
                ),
                standard=(
                    f"Ingest is sequential: {c.nightly_tb:g} TB of new chunks at {c.ingest_mbs:,.0f} MB/s, "
                    f"the ten data drives' streaming rate, in {c.ingest_minutes:g} minutes. One 25 GbE port "
                    f"carries {c.network_mbs:,.0f} MB/s, so the drives, not the link, set the pace. The "
                    f"drive rate is an estimate."
                ),
                expert=f"Ingest {c.ingest_mbs:,.0f} MB/s seq-bound, {c.ingest_minutes:g} min; link {c.network_mbs:,.0f} MB/s.",
            ),
            camera=frame("bays", "perc", "ocp-1"),
            region_ids=["bays", "perc", "ocp-1"],
            layer_reveal=1,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-restore-has-to-seek",
            title="A restore has to seek",
            script=L(
                novice=(
                    f"Getting a machine back is different. Its pieces are wanted in the order its disk needs "
                    f"them, and they lie scattered across all twelve drives. For every piece the arms swing "
                    f"to the right track and wait for the disk to come round. The drives now deliver about "
                    f"{c.restore_mbs:,.0f} megabytes a second, roughly {slower:.0f} times slower than "
                    f"writing. One terabyte takes about {c.restore_hours_per_tb:g} hours."
                ),
                standard=(
                    f"A restore reads chunks in index order, scattered over the platters: every 2 MiB chunk "
                    f"costs a seek and a rotational wait on each drive it touches. The drive model gives "
                    f"{c.restore_mbs:,.0f} MB/s with four chunks outstanding, {slower:.1f} times below "
                    f"streaming: {c.restore_hours_per_tb:g} hours a terabyte."
                ),
                expert=f"Restore {c.restore_mbs:,.0f} MB/s seek-bound, {c.restore_hours_per_tb:g} h/TB.",
            ),
            camera=frame("bays", "perc"),
            region_ids=["bays", "perc"],
            layer_reveal=1,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="every-chunk-checked",
            title="Every chunk, checked",
            script=L(
                novice=(
                    f"The third job is a health check. The server reads all {c.stored_tb:g} terabytes it "
                    f"holds, unpacks every piece and works out its fingerprint. Unpacking and fingerprinting "
                    f"are work for the processor, so this looks like the job where a big processor pays off. "
                    f"Before the next step, decide what you expect."
                ),
                standard=(
                    f"A verify reads all {c.stored_tb:g} TB, decompresses each chunk and checks its SHA-256. "
                    f"Decompression and hashing are processor work, which makes this the stage where a "
                    f"larger processor looks most likely to help."
                ),
                expert=f"Verify: {c.stored_tb:g} TB read, zstd decode, SHA-256.",
            ),
            camera=frame("bays", "perc", "cpu", "dimms-a", "dimms-b"),
            region_ids=["bays", "cpu"],
            layer_reveal=1,
            trace_cursor=6,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"The processor in this story has {SMALLEST.cores} cores. While the server checks "
                        f"everything it holds, how many of them do you think are busy?"
                    ),
                    standard=f"During the verify, how many of the {SMALLEST.model}'s {SMALLEST.cores} cores are busy?",
                    expert=f"Verify: busy cores of {SMALLEST.cores}?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="All eight: checking is heavy work for a processor.",
                        standard="All eight.",
                        expert="8.",
                    )),
                    TourChoice(text=L(
                        novice="About four: half the processor.",
                        standard="About four.",
                        expert="~4.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="Less than one: the processor is mostly waiting.",
                        standard="Less than one.",
                        expert="<1.",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"Less than one. The drives can only hand over about {c.verify_mbs:,.0f} megabytes "
                        f"a second, and one core can check several times that."
                    ),
                    standard=(
                        f"{waiting.cpu_busy_cores:g} of {SMALLEST.cores}: the drives deliver "
                        f"{c.verify_mbs:,.0f} MB/s and one thread checks several times that."
                    ),
                    expert=f"{waiting.cpu_busy_cores:g} cores.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The disks set the clock",
            script=L(
                novice=(
                    f"Here is the answer. The drives hand over about {c.verify_mbs:,.0f} megabytes of pieces "
                    f"a second, because every piece still costs an arm movement. Checking that much keeps "
                    f"{waiting.cpu_busy_cores:g} of the processor's {SMALLEST.cores} cores busy. The other "
                    f"{waiting.cpu_idle_cores:g} wait for the drives. A processor with more cores would just "
                    f"have more cores waiting. In this box the disks set the clock, and the count of jobs "
                    f"the processor holds back is {waiting.cpu_bound_stages}."
                ),
                standard=(
                    f"The drives deliver {c.verify_mbs:,.0f} MB/s of chunks, seek-bound. Decompressing and "
                    f"hashing that occupies {waiting.cpu_busy_cores:g} of the {SMALLEST.model}'s "
                    f"{SMALLEST.cores} cores; {waiting.cpu_idle_cores:g} wait for a head to arrive. Stages "
                    f"limited by the processor: {waiting.cpu_bound_stages}. The disks set the clock."
                ),
                expert=(
                    f"Verify {c.verify_mbs:,.0f} MB/s seek-bound; {waiting.cpu_busy_cores:g}/{SMALLEST.cores} "
                    f"cores; CPU-bound stages {waiting.cpu_bound_stages}."
                ),
            ),
            camera=frame("bays", "perc", "cpu", "dimms-a", "dimms-b"),
            region_ids=["bays", "cpu"],
            layer_reveal=1,
            trace_cursor=SIGNATURE_STEP,
            duration_ms=32_000,
        ),
        TourStep(
            id="a-week-to-check-everything",
            title="A week to check everything",
            script=L(
                novice=(
                    f"At that pace, reading all {c.stored_tb:g} terabytes takes {c.verify_days:g} days. If "
                    f"the check is set to run every week, it only just finishes before the next one starts. "
                    f"And that is with sixteen readers. The backup software starts with one, and with one "
                    f"the twin's estimate is nearly two weeks. A fuller store takes longer in proportion."
                ),
                standard=(
                    f"{c.stored_tb:g} TB at {c.verify_mbs:,.0f} MB/s is {c.verify_days:g} days, with sixteen "
                    f"read threads. Proxmox's default is one, which the model puts at about thirteen days. "
                    f"The time scales with the terabytes stored."
                ),
                expert=f"Verify {c.verify_days:g} d at 16 readers; ~13 d at the default of 1.",
            ),
            camera=frame("bays", "perc"),
            region_ids=["bays"],
            layer_reveal=1,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        TourStep(
            id="four-processors-one-answer",
            title="Four processors, one answer",
            script=L(
                novice=(
                    f"Dell sells this server with four processors, from {SMALLEST.cores} cores to "
                    f"{LARGEST.cores}. The largest costs ${LARGEST.price_delta_usd:,.2f} more on Dell's "
                    f"page. All four give the same three times: {c.ingest_minutes:g} minutes, "
                    f"{c.restore_hours_per_tb:g} hours a terabyte, {c.verify_days:g} days. To change those "
                    f"you change the network card, the controller's strip size or the number of readers. "
                    f"Go to the first page and try it. Remember that every time here is an estimate."
                ),
                standard=(
                    f"The {LARGEST.model} ({LARGEST.cores} cores, +${LARGEST.price_delta_usd:,.2f}) gives the "
                    f"same {c.ingest_minutes:g} minutes, {c.restore_hours_per_tb:g} hours a terabyte and "
                    f"{c.verify_days:g} days as the {SMALLEST.model}. The link, the strip size and the read "
                    f"threads move the clocks; set them on the first page. Every time is an estimate."
                ),
                expert=f"9015 = 9335 on all three clocks; +${LARGEST.price_delta_usd:,.2f} buys none.",
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu"],
            layer_reveal=0,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]
    return Tour(
        id="poweredge-r5715-tour",
        title="Inside an R5715: the disks set the clock",
        intro=L(
            novice=(
                "A guided walk through one backup server and one question: what decides how long its jobs "
                "take. Watch it play, or pause and click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through a night's ingest, a restore and a full verify, and what binds "
                "each. Watch it play, or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated walk: ingest, restore, verify, and what binds each.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
