"""Which night each weekly full runs on (DCI-373).

Pure integer arithmetic: no IO, no clock, no randomness. The twin's trace runs
one first full and then "steady nightly incrementals". This module asks the
question of week two: if the policy also wants a full of every asset once a
week, which night does each one run on, and how long is each night?

Derivation, proofs and the deviations from the catalog spec are in
``spec_week.md`` beside the backend. ``tools/ppo_week_tables.py`` shares no code
with this file, regenerates the estate from its seed, re-evaluates every night
and finds the week's optimum a different way; ``tests/test_week.py`` compares
the two.

The model
---------

* The estate is illustrative: 180 virtual machines, 40 databases and 20 NAS
  shares (the engine's ``ASSETS``), sizes drawn once from lognormal
  distributions (seed 371) and frozen below in whole megabytes.
* The storage unit admits ``S`` streams at once, and one job holds one stream
  at ``r`` GB an hour. Both are estimates, not Dell's figures.
* A night runs the fulls assigned to it and an incremental of every other
  asset. Jobs are not preempted, so a night on ``S`` identical streams is the
  scheduling problem P||Cmax. Each night is scheduled longest job first (LPT).
* Two lower bounds hold for any schedule of a night: the work divided by the
  streams, and the single longest job.
* The week's floor is the larger of the week's work spread evenly over seven
  nights and ``S`` streams, and the longest job that has to run on some night.

Work is counted in megabytes, so every comparison and every tie is exact and
the answer does not depend on float rounding. Hours appear only on the way out.

What is Dell's and what is not
------------------------------

Dell's Dynamic NAS Protection white paper (read 2026-12-18) says a NAS share is
divided into slices, by default 200 GB or 1 million files, each "serviced by an
individual stream", and that the feature is "forever incremental backup and no
periodic full". Dell's virtual machine white paper (read 2026-12-18) says a
backup after the first reads only the changed blocks and overlays them on the
last copy "to generate a new full backup". Nothing read says how a database
agent splits a job, so databases are never split here. Stream limits of Data
Domain models are in Dell support articles that could not be read; ``S`` is an
estimate.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from functools import lru_cache

from twinkit.models import CamelModel

NIGHTS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")

MB_PER_GB = 1000

#: Estimates. Dell publishes stream limits per Data Domain model in support
#: articles that could not be read; one stream's speed depends on the client,
#: the network and the data.
STREAMS = 16
GB_PER_HOUR = 468.0   # 130 MB/s
WINDOW_H = 8.0        # 22:00 to 06:00
#: Dell's default slice for Dynamic NAS Protection (the file-count limit and
#: the 30% tolerance are not modelled).
SLICE_GB = 200


@dataclass(frozen=True)
class Kind:
    id: str
    label: str
    plural: str
    change_pct: int          # of the asset's size, each day (estimate)
    splittable: bool         # True only where a Dell page was read saying so
    forever_incremental: bool  # True only where a Dell page was read saying so


KINDS: dict[str, Kind] = {
    "vm": Kind("vm", "virtual machine", "virtual machines", 3, False, True),
    "db": Kind("db", "database", "databases", 5, False, False),
    "nas": Kind("nas", "NAS share", "NAS shares", 1, True, True),
}

#: Sizes in MB. ``random.Random(371).lognormvariate`` per kind, in this order:
#: mean 100 GB and CV 0.8, mean 500 GB and CV 0.6, mean 1,500 GB and CV 0.7.
#: Frozen here because a pure module cannot import ``random``; the tool
#: regenerates them and the test compares.
SIZES_MB: dict[str, tuple[int, ...]] = {
    "vm": (
        52_864, 181_922, 107_113, 126_989, 76_521, 78_944, 380_789, 182_076,
        64_565, 57_064, 113_340, 19_870, 122_807, 57_923, 27_094, 54_008,
        36_005, 51_052, 75_395, 219_384, 141_974, 154_498, 75_750, 73_926,
        53_692, 56_958, 82_255, 118_167, 105_946, 102_184, 41_550, 45_143,
        149_438, 71_260, 63_409, 67_299, 49_162, 56_036, 133_809, 130_311,
        63_010, 109_294, 147_027, 20_041, 62_180, 28_534, 56_298, 123_949,
        218_593, 88_147, 24_655, 29_188, 99_467, 41_329, 41_921, 24_885,
        226_681, 114_916, 31_474, 98_060, 45_474, 77_435, 904_910, 94_975,
        108_565, 30_163, 29_232, 75_398, 86_051, 100_678, 39_121, 70_901,
        40_178, 55_388, 275_138, 68_369, 63_765, 74_895, 25_940, 78_789,
        40_987, 244_221, 150_296, 75_069, 55_580, 126_216, 57_559, 197_032,
        59_499, 27_125, 209_322, 28_290, 145_968, 105_839, 113_067, 47_283,
        51_755, 50_994, 31_400, 50_633, 35_759, 178_718, 185_074, 52_466,
        83_369, 94_185, 95_065, 92_175, 591_831, 168_137, 424_627, 71_200,
        34_531, 82_162, 35_534, 49_508, 214_872, 160_923, 47_201, 37_153,
        99_492, 58_502, 68_800, 161_639, 64_063, 74_195, 53_007, 41_490,
        100_958, 177_918, 80_410, 116_671, 33_656, 76_980, 117_337, 87_507,
        58_776, 211_943, 73_389, 50_432, 112_859, 133_319, 212_904, 108_594,
        371_373, 88_305, 66_505, 87_863, 74_973, 76_230, 149_704, 141_835,
        260_515, 49_336, 124_002, 136_155, 65_359, 77_546, 119_457, 224_737,
        134_311, 128_067, 115_780, 58_799, 122_979, 72_622, 80_893, 29_033,
        58_562, 37_135, 201_596, 39_434, 82_694, 88_373, 53_282, 47_562,
        92_352, 29_164, 81_384, 37_148,
    ),
    "db": (
        471_269, 200_029, 205_819, 168_035, 743_057, 1_185_946, 406_585, 1_241_610,
        495_905, 441_105, 162_029, 856_578, 903_765, 307_065, 1_109_022, 103_058,
        280_807, 197_839, 195_021, 629_166, 372_826, 1_100_428, 532_360, 293_275,
        453_975, 710_442, 398_342, 159_036, 710_904, 1_052_030, 563_812, 694_979,
        278_692, 486_682, 174_072, 703_918, 868_534, 341_273, 399_985, 292_052,
    ),
    "nas": (
        904_110, 1_428_967, 2_758_639, 820_207, 303_942, 1_464_503, 1_894_216, 373_563,
        808_153, 690_428, 1_187_456, 2_332_160, 841_111, 874_755, 1_335_032, 1_456_329,
        421_648, 862_475, 1_822_985, 1_752_876,
    ),
}


@dataclass(frozen=True)
class Asset:
    id: str
    kind: str
    size_mb: int
    change_pct: int
    splittable: bool


def _estate() -> tuple[Asset, ...]:
    out: list[Asset] = []
    for kind_id, sizes in SIZES_MB.items():
        k = KINDS[kind_id]
        out.extend(
            Asset(f"{kind_id}-{i + 1:03d}", kind_id, size, k.change_pct, k.splittable)
            for i, size in enumerate(sizes)
        )
    return tuple(out)


ESTATE: tuple[Asset, ...] = _estate()


@dataclass(frozen=True)
class Mode:
    """What moves a full's worth of data once a week."""

    id: str
    label: str
    full_kinds: tuple[str, ...]
    slicing: bool
    basis: str


MODES: tuple[Mode, ...] = (
    Mode(
        "every-asset", "Every asset, one stream each", ("vm", "db", "nas"), False,
        "The twin's what-if: a classic weekly full of everything, no job split.",
    ),
    Mode(
        "nas-sliced", "Every asset, NAS shares sliced at 200 GB", ("vm", "db", "nas"), True,
        "The same weekly fulls, with each NAS share cut into slices the way "
        "Dell's Dynamic NAS Protection paper describes. That paper also says "
        "NAS shares need no periodic full, so this is still a what-if.",
    ),
    Mode(
        "databases-only", "Databases only: VMs and NAS shares stay incremental", ("db",), False,
        "What Dell's papers describe for Data Manager: after the first full, "
        "VM and NAS backups move only changes. Weekly database fulls are the "
        "twin's assumption.",
    ),
)

SCHEDULES: tuple[tuple[str, str], ...] = (
    ("one-night", "All on Sunday"),
    ("by-bytes", "Even by bytes"),
    ("by-hours", "Even by hours"),
)

#: The most night evaluations the swap search may spend on one plan.
SWAP_BUDGET = 4000


# --- one job, one night --------------------------------------------------------


def incremental_mb(a: Asset) -> int:
    """One night's changed data, rounded to the megabyte."""
    return (a.size_mb * a.change_pct + 50) // 100


def full_jobs_mb(a: Asset, slice_mb: int = 0) -> tuple[int, ...]:
    """The jobs one full becomes. A splittable asset larger than the slice is
    cut into ``ceil(size / slice)`` slices that differ by at most 1 MB."""
    if slice_mb > 0 and a.splittable and a.size_mb > slice_mb:
        m = -(-a.size_mb // slice_mb)
        q, extra = divmod(a.size_mb, m)
        return (q + 1,) * extra + (q,) * (m - extra)
    return (a.size_mb,)


def lpt(jobs: list[int] | tuple[int, ...], streams: int) -> int:
    """Makespan of longest-job-first on ``streams`` identical streams."""
    loads = [0] * streams
    for p in sorted(jobs, reverse=True):
        heapq.heapreplace(loads, loads[0] + p)
    return max(loads)


def night_bound(jobs: list[int] | tuple[int, ...], streams: int) -> int:
    """No schedule of these jobs ends sooner: the work over the streams
    (rounded up, since job sizes are whole), or the longest job."""
    if not jobs:
        return 0
    return max(-(-sum(jobs) // streams), max(jobs))


def graham_factor(streams: int) -> float:
    """LPT is never more than this times the optimum (Graham, 1969)."""
    return 4 / 3 - 1 / (3 * streams)


# --- a week -----------------------------------------------------------------------


@dataclass(frozen=True)
class Problem:
    assets: tuple[Asset, ...]
    full_kinds: tuple[str, ...]
    slice_mb: int
    streams: int
    nights: int

    def has_full(self, a: Asset) -> bool:
        return a.kind in self.full_kinds

    def night_jobs(self, assignment: tuple[int, ...], night: int) -> list[tuple[int, int, str]]:
        """(size, asset index, what) for every job of one night."""
        jobs: list[tuple[int, int, str]] = []
        for i, a in enumerate(self.assets):
            if self.has_full(a) and assignment[i] == night:
                pieces = full_jobs_mb(a, self.slice_mb)
                what = "slice" if len(pieces) > 1 else "full"
                jobs.extend((p, i, what) for p in pieces)
            else:
                jobs.append((incremental_mb(a), i, "incremental"))
        return jobs

    def makespan(self, assignment: tuple[int, ...], night: int) -> int:
        return lpt([j[0] for j in self.night_jobs(assignment, night)], self.streams)

    def floor(self) -> tuple[int, int, int]:
        """(floor, work part, longest-job part) for the busiest night of any
        assignment. The work part is the week's work over the nights and the
        streams, rounded up: an asset with a weekly full runs it once and its
        incremental on the other nights."""
        work = 0
        longest = 0
        for a in self.assets:
            inc = incremental_mb(a)
            if self.has_full(a):
                work += a.size_mb + (self.nights - 1) * inc
                longest = max(longest, max(full_jobs_mb(a, self.slice_mb)))
                if self.nights > 1:
                    longest = max(longest, inc)
            else:
                work += self.nights * inc
                longest = max(longest, inc)
        work_part = -(-work // (self.nights * self.streams))
        return max(work_part, longest), work_part, longest

    def floor_limiter(self) -> tuple[int, str]:
        """(asset index, what) of the longest job that must run on some night."""
        best = (-1, 0, "full")
        for i, a in enumerate(self.assets):
            if self.has_full(a):
                pieces = full_jobs_mb(a, self.slice_mb)
                cand = (max(pieces), i, "slice" if len(pieces) > 1 else "full")
            else:
                cand = (incremental_mb(a), i, "incremental")
            if cand[0] > best[0]:
                best = cand
        return best[1], best[2]


def one_night(p: Problem) -> tuple[int, ...]:
    """Every full on the first night."""
    return tuple(0 for _ in p.assets)


def by_bytes(p: Problem) -> tuple[int, ...]:
    """Largest full first, each to the night holding the fewest bytes of fulls
    so far (ties: the earlier night)."""
    held = [0] * p.nights
    out = [0] * len(p.assets)
    order = sorted(
        (i for i, a in enumerate(p.assets) if p.has_full(a)),
        key=lambda i: (-p.assets[i].size_mb, i),
    )
    for i in order:
        n = min(range(p.nights), key=lambda n: (held[n], n))
        out[i] = n
        held[n] += p.assets[i].size_mb
    return tuple(out)


@dataclass(frozen=True)
class Search:
    assignment: tuple[int, ...]
    swaps_accepted: int
    evaluations: int
    stopped_by: str   # "floor" | "no-swap" | "budget"


def by_hours(p: Problem, swap_budget: int = SWAP_BUDGET) -> Search:
    """Largest full first, each to the night whose LPT makespan is smallest
    once it is added (ties: fewest fulls, then the earlier night). Then swap
    fulls between a busiest night and the others while that shortens it."""
    n_assets = len(p.assets)
    # Per night: asset index -> that asset's jobs on that night.
    base = [(incremental_mb(a),) for a in p.assets]
    jobs: list[list[tuple[int, ...]]] = [list(base) for _ in range(p.nights)]
    fulls = [full_jobs_mb(a, p.slice_mb) for a in p.assets]
    count = [0] * p.nights
    out = [0] * n_assets

    def span(night: int) -> int:
        return lpt([x for piece in jobs[night] for x in piece], p.streams)

    order = sorted(
        (i for i, a in enumerate(p.assets) if p.has_full(a)),
        key=lambda i: (-p.assets[i].size_mb, i),
    )
    for i in order:
        best: tuple[int, int, int] | None = None
        for n in range(p.nights):
            jobs[n][i] = fulls[i]
            key = (span(n), count[n], n)
            jobs[n][i] = base[i]
            if best is None or key < best:
                best = key
        assert best is not None
        n = best[2]
        jobs[n][i] = fulls[i]
        count[n] += 1
        out[i] = n

    floor = p.floor()[0]
    spans = [span(n) for n in range(p.nights)]
    accepted = evaluations = 0
    stopped = "no-swap"
    improved = True
    while improved:
        improved = False
        top = max(spans)
        if top <= floor:
            stopped = "floor"
            break
        b = spans.index(top)
        mine = [i for i in order if out[i] == b]
        for i in mine:
            for j in order:
                n = out[j]
                if n == b or p.assets[j].size_mb >= p.assets[i].size_mb:
                    continue
                if evaluations >= swap_budget:
                    stopped = "budget"
                    break
                # Try i on night n and j on night b.
                jobs[b][i], jobs[b][j] = base[i], fulls[j]
                jobs[n][i], jobs[n][j] = fulls[i], base[j]
                new_b, new_n = span(b), span(n)
                evaluations += 2
                if max(new_b, new_n) < top:
                    out[i], out[j] = n, b
                    spans[b], spans[n] = new_b, new_n
                    accepted += 1
                    improved = True
                    break
                jobs[b][i], jobs[b][j] = fulls[i], base[j]
                jobs[n][i], jobs[n][j] = base[i], fulls[j]
            if improved or stopped == "budget":
                break
        if stopped == "budget":
            break
    return Search(tuple(out), accepted, evaluations, stopped)


# --- what the wire carries --------------------------------------------------------


class Limiter(CamelModel):
    asset_id: str
    kind: str
    kind_label: str
    size_gb: float
    what: str            # "full" | "slice" | "incremental"
    job_h: float


class NightPlan(CamelModel):
    night: int           # 0 = Sunday
    name: str
    fulls: int
    full_gb: float
    jobs: int
    makespan_h: float    # LPT
    work_bound_h: float
    job_bound_h: float
    binding: str         # "work" | "longest-job"
    limiter: Limiter
    # LPT's makespan less the larger bound. Zero proves the night optimal.
    gap_h: float
    over_window_h: float


class WeekPlan(CamelModel):
    id: str              # "<mode>/<schedule>"
    mode: str
    schedule: str
    # Night index of each asset's full, in the order of ``assets``; -1 where
    # the asset has no weekly full in this mode.
    assignment: list[int]
    nights: list[NightPlan]
    busiest_h: float
    quietest_h: float
    busiest_night: int
    # The floor for the busiest night of any assignment in this mode.
    floor_h: float
    floor_work_h: float
    floor_job_h: float
    floor_binding: str
    floor_limiter: Limiter
    gap_h: float
    # True when the busiest night equals the floor: no assignment does better.
    at_floor: bool
    fits_window: bool
    swaps_accepted: int = 0
    swap_evaluations: int = 0
    stopped_by: str = ""


class ModeRow(CamelModel):
    id: str
    label: str
    basis: str
    full_kinds: list[str]
    slicing: bool
    fulls: int
    full_tb: float


class ScheduleRow(CamelModel):
    id: str
    label: str


class KindRow(CamelModel):
    id: str
    label: str
    plural: str
    count: int
    total_gb: float
    largest_gb: float
    change_pct: int
    splittable: bool
    forever_incremental: bool


class AssetRow(CamelModel):
    id: str
    kind: str
    size_gb: float


class SourceRef(CamelModel):
    label: str
    url: str


class WeekResponse(CamelModel):
    streams: int
    gb_per_hour: float
    slice_gb: int
    window_h: float
    graham_factor: float
    nights: list[str]
    total_tb: float
    incremental_tb: float
    kinds: list[KindRow]
    assets: list[AssetRow]
    modes: list[ModeRow]
    schedules: list[ScheduleRow]
    plans: list[WeekPlan]
    # The reading under the bars, and what is an estimate.
    rule: str
    note: str
    sources: list[SourceRef]


SOURCES: tuple[SourceRef, ...] = (
    SourceRef(
        label=(
            "Dell white paper, PowerProtect Data Manager: Dynamic NAS Protection "
            "(slices of 200 GB or 1 million files, one stream a slice; forever "
            "incremental)"
        ),
        url="https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-manager-dynamic-nas-protection-1",
    ),
    SourceRef(
        label=(
            "Dell white paper, PowerProtect Data Manager: virtual machine backup "
            "and recovery (a later backup moves only changed blocks)"
        ),
        url="https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1",
    ),
)


def _hours(mb: int | float, gb_per_hour: float) -> float:
    return round(mb / MB_PER_GB / gb_per_hour, 4)


def _gb(mb: int) -> float:
    return round(mb / MB_PER_GB, 3)


def _limiter(p: Problem, index: int, what: str, job_mb: int, gb_per_hour: float) -> Limiter:
    a = p.assets[index]
    return Limiter(
        asset_id=a.id, kind=a.kind, kind_label=KINDS[a.kind].label if a.kind in KINDS else a.kind,
        size_gb=_gb(a.size_mb), what=what, job_h=_hours(job_mb, gb_per_hour),
    )


def build_plan(p: Problem, mode_id: str, schedule: str, gb_per_hour: float,
               window_h: float) -> WeekPlan:
    search: Search | None = None
    if schedule == "one-night":
        assignment = one_night(p)
    elif schedule == "by-bytes":
        assignment = by_bytes(p)
    else:
        search = by_hours(p)
        assignment = search.assignment
    window_mb = window_h * gb_per_hour * MB_PER_GB
    rows: list[NightPlan] = []
    spans: list[int] = []
    for n in range(p.nights):
        jobs = p.night_jobs(assignment, n)
        sizes = [j[0] for j in jobs]
        span = lpt(sizes, p.streams)
        spans.append(span)
        longest = max(jobs, key=lambda j: (j[0], -j[1]))
        work = sum(sizes)
        full_assets = [a for i, a in enumerate(p.assets) if p.has_full(a) and assignment[i] == n]
        rows.append(NightPlan(
            night=n, name=NIGHTS[n % len(NIGHTS)],
            fulls=len(full_assets), full_gb=_gb(sum(a.size_mb for a in full_assets)),
            jobs=len(jobs), makespan_h=_hours(span, gb_per_hour),
            work_bound_h=_hours(work / p.streams, gb_per_hour),
            job_bound_h=_hours(longest[0], gb_per_hour),
            binding="work" if work > longest[0] * p.streams else "longest-job",
            limiter=_limiter(p, longest[1], longest[2], longest[0], gb_per_hour),
            gap_h=_hours(span - night_bound(sizes, p.streams), gb_per_hour),
            over_window_h=_hours(max(0.0, span - window_mb), gb_per_hour),
        ))
    floor, work_part, job_part = p.floor()
    lim_index, lim_what = p.floor_limiter()
    top = max(spans)
    return WeekPlan(
        id=f"{mode_id}/{schedule}", mode=mode_id, schedule=schedule,
        assignment=[assignment[i] if p.has_full(a) else -1 for i, a in enumerate(p.assets)],
        nights=rows,
        busiest_h=_hours(top, gb_per_hour), quietest_h=_hours(min(spans), gb_per_hour),
        busiest_night=spans.index(top),
        floor_h=_hours(floor, gb_per_hour), floor_work_h=_hours(work_part, gb_per_hour),
        floor_job_h=_hours(job_part, gb_per_hour),
        floor_binding="work" if work_part > job_part else "longest-job",
        floor_limiter=_limiter(p, lim_index, lim_what, job_part, gb_per_hour),
        gap_h=_hours(top - floor, gb_per_hour),
        at_floor=top == floor,
        fits_window=top <= window_mb,
        swaps_accepted=search.swaps_accepted if search else 0,
        swap_evaluations=search.evaluations if search else 0,
        stopped_by=search.stopped_by if search else "",
    )


def problem(mode: Mode, streams: int = STREAMS, slice_gb: int = SLICE_GB,
            assets: tuple[Asset, ...] = ESTATE, nights: int = len(NIGHTS)) -> Problem:
    return Problem(
        assets=assets, full_kinds=mode.full_kinds,
        slice_mb=slice_gb * MB_PER_GB if mode.slicing else 0,
        streams=streams, nights=nights,
    )


@lru_cache(maxsize=32)
def _plans(streams: int, gb_per_hour: float, slice_gb: int, window_h: float) -> tuple[WeekPlan, ...]:
    return tuple(
        build_plan(problem(mode, streams, slice_gb), mode.id, schedule, gb_per_hour, window_h)
        for mode in MODES
        for schedule, _ in SCHEDULES
    )


def answer(streams: int = STREAMS, gb_per_hour: float = GB_PER_HOUR,
           slice_gb: int = SLICE_GB, window_h: float = WINDOW_H,
           rule: str = "", note: str = "") -> WeekResponse:
    total = sum(a.size_mb for a in ESTATE)
    inc = sum(incremental_mb(a) for a in ESTATE)
    kinds = []
    for k in KINDS.values():
        sizes = [a.size_mb for a in ESTATE if a.kind == k.id]
        kinds.append(KindRow(
            id=k.id, label=k.label, plural=k.plural, count=len(sizes),
            total_gb=_gb(sum(sizes)), largest_gb=_gb(max(sizes)),
            change_pct=k.change_pct, splittable=k.splittable,
            forever_incremental=k.forever_incremental,
        ))
    modes = []
    for m in MODES:
        sizes = [a.size_mb for a in ESTATE if a.kind in m.full_kinds]
        modes.append(ModeRow(
            id=m.id, label=m.label, basis=m.basis, full_kinds=list(m.full_kinds),
            slicing=m.slicing, fulls=len(sizes), full_tb=round(sum(sizes) / 1e6, 3),
        ))
    return WeekResponse(
        streams=streams, gb_per_hour=gb_per_hour, slice_gb=slice_gb, window_h=window_h,
        graham_factor=round(graham_factor(streams), 4),
        nights=list(NIGHTS),
        total_tb=round(total / 1e6, 3), incremental_tb=round(inc / 1e6, 3),
        kinds=kinds,
        assets=[AssetRow(id=a.id, kind=a.kind, size_gb=_gb(a.size_mb)) for a in ESTATE],
        modes=modes,
        schedules=[ScheduleRow(id=s, label=label) for s, label in SCHEDULES],
        plans=list(_plans(streams, gb_per_hour, slice_gb, window_h)),
        rule=rule, note=note, sources=list(SOURCES),
    )
