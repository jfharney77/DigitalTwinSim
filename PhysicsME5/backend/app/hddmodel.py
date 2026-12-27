"""DCI-278: what a 7,200 rpm drive's mechanics say about scattered reads.

The engine treats a 7.2k drive as two constants (80 IOPS, 10 ms). This module
derives those from a positioning model (``twinkit/hdd.py``) and adds what the
constants cannot say: how random IOPS grow with queue depth, and how fast a
RAID 6 set reads data that is scattered in chunks, as a restore or a verify
of a deduplicating backup store does.

It is served on its own route (``GET /api/drive-model``) and changes nothing
in the engine: no constant moved and every trace is byte-identical.

The simulated tables are pinned below so the page costs nothing to serve.
``recompute_*`` rebuild them from ``twinkit.hdd`` (about a minute in all);
``tests/test_hdd_model.py`` rebuilds a sample exactly, and compares the whole
approach with the independent ``tools/hdd_stripe_tables.py``. Pure: no I/O.

Sourced (read 2026-12-19): 7,200 rpm and the 285 MB/s outer rate (Seagate
Exos X20 datasheet); the two random-read figures the model is checked
against (Exos X20: 168 IOPS at queue depth 16; WD Ultrastar DC HC560: 212 at
32). Estimates: track-to-track seek, full-stroke seek, inner/outer radius
ratio, the square-root seek curve, uniform chunk placement, strip sizes.
"""

from __future__ import annotations

from twinkit.hdd import (
    EXOS_X20_CLASS,
    KIB,
    MIB,
    StripeSet,
    chunk_read_estimate,
    chunk_read_stats,
    fit_power_law,
    iops_qd1,
    mean_seek_ms,
    mean_seek_uniform_stroke_ms,
    random_iops,
    revolution_ms,
    service_ms_qd1,
    streaming_mbs,
    stripe_streaming_mbs,
)
from twinkit.models import CamelModel

from .constants import value as C
from .leveling import L

EXOS_URL = "https://www.seagate.com/content/dam/seagate/migrated-assets/www-content/datasheets/pdfs/exos-x20-channel-DS2080-2111US-en_US.pdf"
HC560_URL = "https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc560.pdf"

DRIVE = EXOS_X20_CLASS
SET_DRIVES = 12                 # the ME5012 rebuild preset: twelve 20 TB drives
SEEDS = 10
CHUNKS_MEASURED = 5000
CHUNKS_WARMUP = 500
IOPS_SEEDS = 3

QUEUES = (1, 2, 4, 8, 16, 32)
SIZES = (4 * KIB, 256 * KIB, MIB)
GRID_CHUNKS = (2 * MIB, 4 * MIB)
GRID_STRIPS = (64 * KIB, MIB)
GRID_READERS = (1, 2, 4, 8, 16, 32, 64)
DEGRADED_READERS = (1, 16)

# --- Pinned simulation output (regenerate with recompute_*) ------------------
# Random-read IOPS by request size at QUEUES, mean of IOPS_SEEDS seeds.
PINNED_IOPS: dict[int, tuple[float, ...]] = {
    # PINNED_IOPS_BEGIN
    4096: (78.1, 94.0, 112.0, 134.6, 162.7, 198.5),
    262144: (71.1, 84.3, 98.8, 114.7, 133.7, 155.7),
    1048576: (56.0, 63.8, 72.6, 81.6, 91.0, 100.0),
    # PINNED_IOPS_END
}
# (chunk bytes, strip bytes, readers, MB/s, 95% half-width) over SEEDS seeds.
PINNED_CHUNKS: tuple[tuple[int, int, int, float, float], ...] = (
    # PINNED_CHUNKS_BEGIN
    (2097152, 65536, 1, 121.5, 0.2),
    (2097152, 65536, 2, 143.3, 0.3),
    (2097152, 65536, 4, 170.4, 0.3),
    (2097152, 65536, 8, 202.4, 0.2),
    (2097152, 65536, 16, 235.8, 0.5),
    (2097152, 65536, 32, 273.3, 0.3),
    (2097152, 65536, 64, 318.9, 0.6),
    (2097152, 1048576, 1, 106.9, 0.3),
    (2097152, 1048576, 2, 184.4, 0.6),
    (2097152, 1048576, 4, 288.9, 1.1),
    (2097152, 1048576, 8, 413.0, 2.1),
    (2097152, 1048576, 16, 542.2, 2.4),
    (2097152, 1048576, 32, 666.7, 2.2),
    (2097152, 1048576, 64, 784.8, 1.8),
    (4194304, 65536, 1, 229.4, 0.5),
    (4194304, 65536, 2, 268.4, 0.6),
    (4194304, 65536, 4, 316.1, 0.6),
    (4194304, 65536, 8, 372.2, 0.6),
    (4194304, 65536, 16, 428.0, 0.8),
    (4194304, 65536, 32, 487.9, 1.0),
    (4194304, 65536, 64, 552.7, 1.2),
    (4194304, 1048576, 1, 198.1, 0.2),
    (4194304, 1048576, 2, 306.9, 1.0),
    (4194304, 1048576, 4, 430.6, 1.1),
    (4194304, 1048576, 8, 563.4, 1.5),
    (4194304, 1048576, 16, 696.0, 2.1),
    (4194304, 1048576, 32, 823.6, 2.0),
    (4194304, 1048576, 64, 945.9, 1.9),
    # PINNED_CHUNKS_END
)
# 2 MiB chunks: (strip bytes, readers, drives failed, MB/s, half-width).
PINNED_DEGRADED: tuple[tuple[int, int, int, float, float], ...] = (
    # PINNED_DEGRADED_BEGIN
    (65536, 1, 0, 121.5, 0.2),
    (65536, 1, 1, 121.0, 0.2),
    (65536, 1, 2, 121.0, 0.3),
    (65536, 16, 0, 235.8, 0.5),
    (65536, 16, 1, 233.1, 0.2),
    (65536, 16, 2, 232.6, 0.6),
    (1048576, 1, 0, 106.9, 0.3),
    (1048576, 1, 1, 103.5, 0.1),
    (1048576, 1, 2, 102.4, 0.1),
    (1048576, 16, 0, 542.2, 2.4),
    (1048576, 16, 1, 334.2, 0.3),
    (1048576, 16, 2, 276.5, 0.3),
    # PINNED_DEGRADED_END
)


def recompute_iops() -> dict[int, tuple[float, ...]]:
    return {
        size: tuple(
            round(sum(random_iops(DRIVE, size, q, seed) for seed in range(IOPS_SEEDS))
                  / IOPS_SEEDS, 1)
            for q in QUEUES)
        for size in SIZES
    }


def recompute_cell(chunk: int, strip: int, readers: int,
                   failed: int = 0) -> tuple[float, float]:
    mean, half = chunk_read_stats(
        StripeSet(DRIVE, SET_DRIVES, 2, strip, failed), chunk, readers,
        SEEDS, CHUNKS_MEASURED, CHUNKS_WARMUP)
    return round(mean, 1), round(half, 1)


def recompute_chunks() -> tuple[tuple[int, int, int, float, float], ...]:
    return tuple(
        (chunk, strip, readers) + recompute_cell(chunk, strip, readers)
        for chunk in GRID_CHUNKS for strip in GRID_STRIPS for readers in GRID_READERS)


def recompute_degraded() -> tuple[tuple[int, int, int, float, float], ...]:
    return tuple(
        (strip, readers, failed) + recompute_cell(2 * MIB, strip, readers, failed)
        for strip in GRID_STRIPS for readers in DEGRADED_READERS for failed in (0, 1, 2))


# --- Wire models ---------------------------------------------------------------

class DriveFigure(CamelModel):
    id: str
    label: str
    value: float
    unit: str
    basis: str              # "sourced" | "estimate" | "derived"
    note: str


class TwinConstant(CamelModel):
    """One of the engine's flat constants beside what the model derives."""
    id: str
    label: str
    constant: float
    derived: float
    unit: str
    diff_pct: float         # (constant - derived) / derived
    note: str


class QueuePoint(CamelModel):
    queue: int
    iops: float
    fit_iops: float


class QueueSeries(CamelModel):
    size_bytes: int
    label: str
    points: list[QueuePoint]
    exponent: float         # a in iops(Q) = iops(1) * Q^a
    fit_worst_pct: float    # the fit's largest error against the simulation


class DatasheetCheck(CamelModel):
    drive: str
    figure: str
    published: float
    model: float
    diff_pct: float
    url: str


class Streaming(CamelModel):
    outer_mbs: float
    mean_mbs: float
    inner_mbs: float
    data_drives: int
    set_mbs: float
    set_data_tb: float
    full_read_days: float


class ChunkCell(CamelModel):
    chunk_bytes: int
    strip_bytes: int
    readers: int
    mbs: float
    half_width_mbs: float
    drives_touched: float
    full_read_days: float       # reading the whole set's data once at this rate
    slower_than_streaming: float
    estimate_mbs: float         # the two-limit closed form
    estimate_error_pct: float
    limited_by: str             # "readers" | "drives", by the closed form


class DegradedCell(CamelModel):
    strip_bytes: int
    readers: int
    failed: int
    mbs: float
    half_width_mbs: float
    drives_touched: float


class DriveModel(CamelModel):
    title: str
    summary: str
    drive_name: str
    figures: list[DriveFigure]
    twin_constants: list[TwinConstant]
    queue: list[QueueSeries]
    datasheet: list[DatasheetCheck]
    streaming: Streaming
    set_drives: int
    chunks: list[ChunkCell]
    degraded: list[DegradedCell]
    crossover_readers: int      # first reader count where 1 MiB strips win, 2 MiB chunks
    estimate_worst_pct: float
    seeds: int
    chunks_measured: int
    notes: list[str]


def _label(size: int) -> str:
    return f"{size // MIB} MiB" if size >= MIB else f"{size // KIB} KiB"


def _pct(a: float, b: float) -> float:
    return round((a - b) / b * 100.0, 1)


def build() -> DriveModel:
    d = DRIVE
    rev = revolution_ms(d)
    seek = mean_seek_ms(d)
    service = service_ms_qd1(d, 4 * KIB)
    qd1 = iops_qd1(d, 4 * KIB)
    figures = [
        DriveFigure(id="rpm", label="spindle speed", value=d.rpm, unit="rpm",
                    basis="sourced", note="Seagate Exos X20 datasheet"),
        DriveFigure(id="outer", label="outer-track transfer rate", value=d.r_out_mbs,
                    unit="MB/s", basis="sourced",
                    note="Seagate Exos X20 datasheet, maximum sustained rate"),
        DriveFigure(id="track", label="track-to-track seek", value=d.t_min_ms, unit="ms",
                    basis="estimate", note="neither datasheet prints a seek time"),
        DriveFigure(id="full", label="full-stroke seek", value=d.t_full_ms, unit="ms",
                    basis="estimate", note="neither datasheet prints a seek time"),
        DriveFigure(id="rho", label="inner radius ÷ outer radius", value=d.rho, unit="",
                    basis="estimate", note="sets the inner-track rate; not published"),
        DriveFigure(id="turn", label="one revolution", value=round(rev, 3), unit="ms",
                    basis="derived", note="60,000 ÷ rpm"),
        DriveFigure(id="seek", label="mean seek between two random bytes",
                    value=round(seek, 2), unit="ms", basis="derived",
                    note=f"{round(mean_seek_uniform_stroke_ms(d), 2)} ms if arm "
                         "positions were uniform; more bytes sit on the outer tracks"),
        DriveFigure(id="service", label="one 4 KiB random read, nothing queued",
                    value=round(service, 2), unit="ms", basis="derived",
                    note="mean seek + half a revolution + transfer"),
    ]
    twin_constants = [
        TwinConstant(id="hdd_72k_iops", label="7.2k drive random IOPS",
                     constant=C("hdd_72k_iops"), derived=round(qd1, 1), unit="IOPS",
                     diff_pct=_pct(C("hdd_72k_iops"), qd1),
                     note="The engine's constant agrees with the model at queue depth 1."),
        TwinConstant(id="hdd_72k_latency_ms", label="7.2k drive service time",
                     constant=C("hdd_72k_latency_ms"), derived=round(service, 2), unit="ms",
                     diff_pct=_pct(C("hdd_72k_latency_ms"), service),
                     note="The engine's constant is shorter than the model's, and "
                          "shorter than 1,000 ÷ 80 IOPS = 12.5 ms. It is left as it "
                          "was so no trace moves."),
    ]
    queue: list[QueueSeries] = []
    exponent_small = 0.0
    for size in SIZES:
        sim = PINNED_IOPS[size]
        y1, a, worst = fit_power_law(list(zip(QUEUES, sim)))
        if size == SIZES[0]:
            exponent_small = a
        queue.append(QueueSeries(
            size_bytes=size, label=_label(size),
            points=[QueuePoint(queue=q, iops=v, fit_iops=round(y1 * q ** a, 1))
                    for q, v in zip(QUEUES, sim)],
            exponent=round(a, 3), fit_worst_pct=round(worst * 100.0, 1)))
    small = dict(zip(QUEUES, PINNED_IOPS[SIZES[0]]))
    datasheet = [
        DatasheetCheck(drive="Seagate Exos X20 (20 TB)",
                       figure="4K random read, queue depth 16",
                       published=168, model=small[16], diff_pct=_pct(small[16], 168),
                       url=EXOS_URL),
        DatasheetCheck(drive="WD Ultrastar DC HC560 (20 TB)",
                       figure="4KB random read, queue depth 32",
                       published=212, model=small[32], diff_pct=_pct(small[32], 212),
                       url=HC560_URL),
    ]
    healthy = StripeSet(d, SET_DRIVES, 2, 64 * KIB)
    set_mbs = stripe_streaming_mbs(healthy)
    data_tb = (SET_DRIVES - 2) * d.capacity_bytes / 1e12

    def days(mbs: float) -> float:
        return round(data_tb * 1e6 / mbs / 86400.0, 2)

    streaming = Streaming(
        outer_mbs=d.r_out_mbs, mean_mbs=round(streaming_mbs(d), 1),
        inner_mbs=round(streaming_mbs(d, 1.0), 1), data_drives=SET_DRIVES - 2,
        set_mbs=round(set_mbs, 0), set_data_tb=data_tb, full_read_days=days(set_mbs))
    chunks: list[ChunkCell] = []
    worst_estimate = 0.0
    for chunk, strip, readers, mbs, half in PINNED_CHUNKS:
        est = chunk_read_estimate(StripeSet(d, SET_DRIVES, 2, strip), chunk, readers,
                                  exponent_small)
        err = _pct(est["estimate_mbs"], mbs)
        worst_estimate = max(worst_estimate, abs(err))
        chunks.append(ChunkCell(
            chunk_bytes=chunk, strip_bytes=strip, readers=readers, mbs=mbs,
            half_width_mbs=half, drives_touched=round(est["touched"], 2),
            full_read_days=days(mbs), slower_than_streaming=round(set_mbs / mbs, 1),
            estimate_mbs=round(est["estimate_mbs"], 1), estimate_error_pct=err,
            limited_by="readers" if est["reader_limit_mbs"] <= est["drive_limit_mbs"]
            else "drives"))
    degraded = []
    for strip, readers, failed, mbs, half in PINNED_DEGRADED:
        est = chunk_read_estimate(StripeSet(d, SET_DRIVES, 2, strip, failed), 2 * MIB,
                                  readers, exponent_small)
        degraded.append(DegradedCell(strip_bytes=strip, readers=readers, failed=failed,
                                     mbs=mbs, half_width_mbs=half,
                                     drives_touched=round(est["touched"], 2)))
    by = {(c, s, r): m for c, s, r, m, _ in PINNED_CHUNKS}
    crossover = next(r for r in GRID_READERS
                     if by[(2 * MIB, MIB, r)] > by[(2 * MIB, 64 * KIB, r)])
    small_16 = by[(2 * MIB, 64 * KIB, 16)]
    big_16 = by[(2 * MIB, MIB, 16)]
    ratio = round(set_mbs / small_16, 1)
    gain = round(big_16 / small_16, 1)
    return DriveModel(
        title="Scattered reads on spinning drives",
        summary=L(
            standard=(
                f"Twelve 20 TB drives in RAID 6 stream about {set_mbs / 1000:.2f} GB/s, "
                f"but a verify that reads 2 MiB chunks scattered across the set gets "
                f"{small_16:.0f} MB/s with 64 KiB strips and 16 readers, {ratio} times "
                f"slower, because each chunk makes every drive seek to move a small "
                f"piece. With 1 MiB strips a chunk lands on three drives and the same "
                f"job reads {big_16:.0f} MB/s. Every figure is this model's estimate."),
            novice=(
                f"A hard drive reads fast when the data is in one long run and slowly "
                f"when it has to move its arm for every piece. Twelve 20 TB drives "
                f"working together can read about {set_mbs / 1000:.2f} gigabytes a second "
                f"in a long run. A backup check reads small pieces from all over the "
                f"drives instead. If the array cuts data into small strips, one piece "
                f"is spread over every drive, each drive moves its arm for a sliver, "
                f"and the check reads only {small_16:.0f} megabytes a second, {ratio} "
                f"times slower. With larger strips a piece sits on three drives and the "
                f"check reads {big_16:.0f}. These are estimates from a model, not "
                f"measurements."),
            plain=(
                f"Reading in one long run, twelve 20 TB drives in RAID 6 manage about "
                f"{set_mbs / 1000:.2f} GB/s. Reading 2 MiB pieces from random places, as "
                f"a backup verify does, they manage {small_16:.0f} MB/s when the strip "
                f"size is 64 KiB, which is {ratio} times slower: every piece touches "
                f"every drive, and each drive spends about 13 ms moving to read for "
                f"1 ms. A 1 MiB strip puts a piece on three drives and gives "
                f"{big_16:.0f} MB/s. All of it is a model's estimate."),
            technical=(
                f"RAID 6 of twelve 20 TB 7.2k drives: {set_mbs / 1000:.2f} GB/s "
                f"sequential; 2 MiB chunk reads at 16 outstanding give {small_16:.0f} MB/s "
                f"on 64 KiB strips ({ratio}× slower, every chunk forks to all twelve "
                f"drives) and {big_16:.0f} MB/s on 1 MiB strips (three drives a chunk). "
                f"Shortest-positioning-time-first queueing, fork-join completion; "
                f"estimates."),
            expert=(
                f"12 × 20 TB RAID 6: {set_mbs / 1000:.2f} GB/s streaming; 2 MiB chunks, "
                f"16 readers: {small_16:.0f} MB/s at 64 KiB strips, {big_16:.0f} at "
                f"1 MiB ({gain}×). SPTF, fork-join. Estimates."),
        ),
        drive_name="20 TB, 7,200 rpm enterprise drive",
        figures=figures,
        twin_constants=twin_constants,
        queue=queue,
        datasheet=datasheet,
        streaming=streaming,
        set_drives=SET_DRIVES,
        chunks=chunks,
        degraded=degraded,
        crossover_readers=crossover,
        estimate_worst_pct=worst_estimate,
        seeds=SEEDS,
        chunks_measured=CHUNKS_MEASURED,
        notes=[
            "Strip sizes here are model inputs, not ME5 settings read from Dell.",
            "Chunks start at uniformly random places, the pessimistic case: a real "
            "store may keep a backup's chunks closer together.",
            "Read-ahead, track skew and the drive's cache are not modelled. They "
            "help sequential reads, not scattered ones.",
            "Pure shortest-positioning-time-first has no ageing rule; real firmware "
            "bounds how long a far request waits.",
            "One RAID 6 group of twelve drives, as the twin builds it. The twin's "
            "own footnote says a real ME5 caps a RAID 6 group at ten.",
        ],
    )


DRIVE_MODEL = build() if PINNED_CHUNKS else None
