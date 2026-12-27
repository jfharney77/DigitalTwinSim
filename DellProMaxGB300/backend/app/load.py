"""Where the 240-second model load comes from (DCI-279). Pure arithmetic.

The trace's map stage reads a 480 GB model in 240 s, which is 2.0 GB/s. The
drives are not what makes it 240 s: how the software reads the file is.

    load seconds = model size / min(drive layout rate, loader rate)
                   + the HBM share staged across NVLink-C2C

* **Dell's page, read 2026-12-19:** the storage option is "16TB, 4x4TB M.2
  2280 SSD with DRAM M.2 2280 PCIe Gen5x4 NVMe TLC SED", and the storage
  configuration it lists is "RAID 1 for SSD1 and SSD2, No RAID for SSD3 and
  SSD4". Dell names no drive model, and no stripe across the four drives.
* **Arithmetic:** a PCIe Gen5 x4 link carries 32 GT/s x 4 lanes x 128/130
  = 15.75 GB/s.
* **Estimates, every one:** one drive's sequential read (``DRIVE_SEQ_READ_GBPS``),
  the page-fault loader's pace (``MMAP_FAULT_GBPS``, chosen so the default
  reproduces the trace's 240 s), the two parallel readers' efficiency, and
  the memory the system keeps for itself.

The default (page-fault loader, one drive, pages dropped after they are
copied) is the trace as it stands, so nothing in ``/api/inference`` moves.

The memory check is a capacity check, not a prediction of what Linux evicts:
the 496 GB of LPDDR5X has to hold the 260 GB of weights placed there plus
whatever page cache the loader still holds at its peak.
"""

from __future__ import annotations

from typing import Literal

from .engine import (
    C2C_BW_GBPS,
    LPDDR_GB,
    MODEL_GB,
    WEIGHTS_HBM_GB,
    WEIGHTS_LPDDR_GB,
)
from .leveling import L
from .models import InferenceState, LoadCase, LoadResponse, LoadStage

Loader = Literal["mmap-faults", "parallel-buffered", "parallel-direct"]
Layout = Literal["one-drive", "four-striped"]

DELL_PAGE = "https://www.dell.com/en-us/shop/desktop-computers/spd/dellpromaxwithgb300fct6263"

# PCIe Gen5: 32 GT/s per lane, 128b/130b coding, four lanes, in GB/s.
GEN5_X4_LINK_GBPS = 32 * 4 * (128 / 130) / 8  # 15.75
DRIVES = 4  # Dell's listed configuration
DRIVE_SEQ_READ_GBPS = 12.0  # estimate: Dell names no drive model
MMAP_FAULT_GBPS = 2.0  # estimate, chosen to reproduce the trace's 240 s
BUFFERED_PARALLEL_EFF = 0.95  # estimate
DIRECT_STRIPED_EFF = 0.95  # estimate
OS_RESERVE_GB = 16  # estimate

# What the trace assumes, and so the default.
DEFAULT_LOADER: Loader = "mmap-faults"
DEFAULT_LAYOUT: Layout = "one-drive"
DEFAULT_DROP = True
TRACE_MAP_SECONDS = 240

LOADERS: dict[str, str] = {
    "mmap-faults": "Memory-mapped file, faulted in page by page",
    "parallel-buffered": "Parallel reads through the page cache",
    "parallel-direct": "Parallel direct reads, no page cache",
}
LAYOUTS: dict[str, str] = {
    "one-drive": "Model on one drive",
    "four-striped": "Model striped over four drives",
}
_BOUND_LABEL = {
    "loader": "the loader",
    "one-drive": "one drive's read rate",
    "four-drives": "four drives' read rate",
}
_STAGE_LABEL = {
    "power": "Power on",
    "post": "Firmware and memory training",
    "boot": "Boot",
    "map": "Model load",
    "prefill": "Prefill",
}


def layout_gbps(layout: Layout, drive_gbps: float = DRIVE_SEQ_READ_GBPS,
                link_gbps: float = GEN5_X4_LINK_GBPS) -> float:
    """What the drives can stream: each drive is held to its own link."""
    n = 1 if layout == "one-drive" else DRIVES
    return n * min(drive_gbps, link_gbps)


def loader_gbps(loader: Loader, layout: Layout, drive_gbps: float = DRIVE_SEQ_READ_GBPS,
                link_gbps: float = GEN5_X4_LINK_GBPS) -> float:
    """The rate the model arrives at: the slower of the loader and the drives."""
    drives = layout_gbps(layout, drive_gbps, link_gbps)
    if loader == "mmap-faults":
        return min(MMAP_FAULT_GBPS, drives)
    if loader == "parallel-buffered":
        return BUFFERED_PARALLEL_EFF * drives
    return DIRECT_STRIPED_EFF * drives


def bound_by(loader: Loader, layout: Layout, drive_gbps: float = DRIVE_SEQ_READ_GBPS,
             link_gbps: float = GEN5_X4_LINK_GBPS) -> str:
    """Which term sets the rate: ``loader``, ``one-drive`` or ``four-drives``."""
    if loader == "mmap-faults" and MMAP_FAULT_GBPS < layout_gbps(layout, drive_gbps, link_gbps):
        return "loader"
    return "one-drive" if layout == "one-drive" else "four-drives"


def staging_seconds() -> float:
    """The HBM share crossing NVLink-C2C on its way in: 220 GB / 900 GB/s."""
    return WEIGHTS_HBM_GB / C2C_BW_GBPS


def load_seconds(model_gb: float, loader: Loader, layout: Layout,
                 drive_gbps: float = DRIVE_SEQ_READ_GBPS,
                 link_gbps: float = GEN5_X4_LINK_GBPS) -> float:
    return model_gb / loader_gbps(loader, layout, drive_gbps, link_gbps) + staging_seconds()


def lpddr_peak_gb(loader: Loader, drop_after_copy: bool) -> int:
    """Weights placed in LPDDR5X plus the page cache the loader holds at its
    peak, plus the system's own share."""
    if loader == "mmap-faults":
        # The mapped pages are the placement for the LPDDR5X half. The HBM
        # half's pages stay in the cache until they are dropped.
        placed, cache = 0, (WEIGHTS_LPDDR_GB if drop_after_copy else MODEL_GB)
    elif loader == "parallel-buffered":
        placed, cache = WEIGHTS_LPDDR_GB, (0 if drop_after_copy else MODEL_GB)
    else:  # direct reads bypass the cache
        placed, cache = WEIGHTS_LPDDR_GB, 0
    return OS_RESERVE_GB + placed + cache


def case_id(loader: str, layout: str, drop_after_copy: bool) -> str:
    return f"{loader}.{layout}.{'drop' if drop_after_copy else 'keep'}"


def _stages(trace: list[InferenceState], map_seconds: int) -> list[LoadStage]:
    """Each stage before the first token, with the map replaced."""
    stages, clock = [], 0
    for prev, cur in zip(trace, trace[1:]):
        if cur.phase not in _STAGE_LABEL:
            break
        seconds = map_seconds if cur.phase == "map" else cur.elapsed_seconds - prev.elapsed_seconds
        clock += seconds
        stages.append(LoadStage(phase=cur.phase, label=_STAGE_LABEL[cur.phase],
                                seconds=seconds, ends_at_seconds=clock))
    return stages


def load_case(trace: list[InferenceState], loader: Loader, layout: Layout,
              drop_after_copy: bool) -> LoadCase:
    seconds = load_seconds(MODEL_GB, loader, layout)
    stages = _stages(trace, round(seconds))
    by_phase = {s.phase: s for s in stages}
    # The longest wait: ties go to the earlier stage.
    longest = max(stages, key=lambda s: s.seconds)
    peak = lpddr_peak_gb(loader, drop_after_copy)
    bound = bound_by(loader, layout)
    return LoadCase(
        id=case_id(loader, layout, drop_after_copy),
        loader=loader,
        layout=layout,
        drop_after_copy=drop_after_copy,
        loader_label=LOADERS[loader],
        layout_label=LAYOUTS[layout],
        rate_gbps=round(loader_gbps(loader, layout), 2),
        drives_gbps=round(layout_gbps(layout), 2),
        load_seconds=round(seconds, 1),
        load_bound_by=bound,
        load_bound_label=_BOUND_LABEL[bound],
        lpddr_peak_gb=peak,
        lpddr_margin_gb=LPDDR_GB - peak,
        fits=peak <= LPDDR_GB,
        stages=stages,
        first_token_seconds=stages[-1].ends_at_seconds,
        longest_stage=longest.phase,
        longest_label=longest.label,
        longest_seconds=longest.seconds,
        shorter_than_boot=seconds < by_phase["boot"].seconds,
        shorter_than_post=seconds < by_phase["post"].seconds,
    )


def load_response(trace: list[InferenceState]) -> LoadResponse:
    """Every loader on every layout, with and without dropping pages."""
    cases = [
        load_case(trace, loader, layout, drop)  # type: ignore[arg-type]
        for loader in LOADERS
        for layout in LAYOUTS
        for drop in (True, False)
    ]
    by_id = {c.id: c for c in cases}
    default = by_id[case_id(DEFAULT_LOADER, DEFAULT_LAYOUT, DEFAULT_DROP)]
    one = by_id[case_id("parallel-buffered", "one-drive", True)]
    four = by_id[case_id("parallel-direct", "four-striped", True)]
    kept = by_id[case_id("parallel-buffered", "one-drive", False)]
    boot = next(s for s in default.stages if s.phase == "boot").seconds
    post = next(s for s in default.stages if s.phase == "post").seconds
    link = round(GEN5_X4_LINK_GBPS, 2)
    return LoadResponse(
        title="Where the 240-second load comes from",
        model_gb=MODEL_GB,
        pool_gb=LPDDR_GB,
        os_reserve_gb=OS_RESERVE_GB,
        drives=DRIVES,
        drive_gbps=DRIVE_SEQ_READ_GBPS,
        link_gbps=link,
        mmap_gbps=MMAP_FAULT_GBPS,
        parallel_efficiency=BUFFERED_PARALLEL_EFF,
        staging_seconds=round(staging_seconds(), 2),
        trace_map_seconds=TRACE_MAP_SECONDS,
        default_id=default.id,
        loaders=[{"id": k, "label": v} for k, v in LOADERS.items()],
        layouts=[{"id": k, "label": v} for k, v in LAYOUTS.items()],
        cases=cases,
        summary=L(
            standard=(
                f"The trace loads {MODEL_GB} GB in {TRACE_MAP_SECONDS} s, which is "
                f"{MMAP_FAULT_GBPS:g} GB/s. That is the pace of a loader that maps "
                "the file and lets the weights fault in a page at a time, not the "
                f"pace of the drives. On this page's estimate one drive streams "
                f"about {DRIVE_SEQ_READ_GBPS:g} GB/s, so a loader that reads in "
                f"parallel takes about {one.load_seconds:.0f} s from one drive and "
                f"about {four.load_seconds:.0f} s from four striped drives. With "
                f"either, the {boot} s boot is the longest wait before the first "
                "token, not the load."
            ),
            novice=(
                f"In the walk-through, loading the AI model takes {TRACE_MAP_SECONDS} "
                f"seconds. The model is {MODEL_GB} gigabytes, so that is "
                f"{MMAP_FAULT_GBPS:g} gigabytes a second. The drives are faster than "
                "that. The slow part is the loading program: the simplest kind asks "
                "for the file one small piece at a time, and waits for each piece. "
                f"We estimate that one of these drives can deliver about "
                f"{DRIVE_SEQ_READ_GBPS:g} gigabytes a second. A loading program that "
                f"asks for many pieces at once would then need about "
                f"{one.load_seconds:.0f} seconds using one drive, or about "
                f"{four.load_seconds:.0f} seconds if the model were spread over all "
                f"four. In both cases starting the operating system, {boot} seconds, "
                "becomes the longest wait."
            ),
            plain=(
                f"The walk-through's load is {MODEL_GB} GB in {TRACE_MAP_SECONDS} s, "
                f"or {MMAP_FAULT_GBPS:g} GB/s. The loader sets that pace, not the "
                "drives: it maps the file and reads it a page at a time as the "
                f"pages are touched. One drive is estimated at "
                f"{DRIVE_SEQ_READ_GBPS:g} GB/s. A loader that reads many parts at "
                f"once needs about {one.load_seconds:.0f} s on one drive and about "
                f"{four.load_seconds:.0f} s on four drives joined in a stripe. Then "
                f"the {boot} s boot is the longest wait before the first token."
            ),
            technical=(
                f"{MODEL_GB} GB / {TRACE_MAP_SECONDS} s = {MMAP_FAULT_GBPS:g} GB/s: "
                "an mmap loader's single-threaded fault rate, not the storage "
                f"rate. PCIe Gen5 x4 carries {link} GB/s; one drive is estimated "
                f"at {DRIVE_SEQ_READ_GBPS:g} GB/s sequential. Parallel reads at "
                f"{BUFFERED_PARALLEL_EFF:.0%} of that: {one.load_seconds:.1f} s "
                f"from one drive, {four.load_seconds:.1f} s from a four-drive "
                f"stripe, both under the {boot} s boot and the {post} s POST."
            ),
            expert=(
                f"{MMAP_FAULT_GBPS:g} GB/s is the mmap fault path. Parallel I/O: "
                f"{one.load_seconds:.1f} s (one drive), {four.load_seconds:.1f} s "
                f"(4-wide stripe), drive estimate {DRIVE_SEQ_READ_GBPS:g} GB/s. "
                f"Boot ({boot} s) then dominates."
            ),
        ),
        memory_note=L(
            standard=(
                f"The {LPDDR_GB} GB of LPDDR5X has to hold the {WEIGHTS_LPDDR_GB} GB "
                "of weights placed there, the page cache the loader still holds, "
                f"and about {OS_RESERVE_GB} GB for the system. A buffered loader "
                f"that keeps the whole file cached while it places the weights "
                f"would need {kept.lpddr_peak_gb} GB and does not fit; it has to "
                "drop pages once they are copied. A direct reader never fills the "
                "cache. This is a capacity check, not a prediction of what Linux "
                "evicts."
            ),
            novice=(
                f"The big memory holds {LPDDR_GB} gigabytes. {WEIGHTS_LPDDR_GB} "
                "gigabytes of the model are meant to stay there. While loading, "
                "the operating system also keeps its own temporary copy of what "
                "it has read from the drive. If the loading program keeps that "
                f"whole temporary copy as well, it would need {kept.lpddr_peak_gb} "
                "gigabytes, which is more than there is. So the program has to "
                "let go of each piece once it has been put in place, or read in "
                "a way that makes no temporary copy. These are sums to check "
                "the fit, not a forecast of what the operating system does."
            ),
            expert=(
                f"Peak LPDDR5X = {OS_RESERVE_GB} GB reserve + placed weights + "
                f"page cache held. Buffered without dropping: "
                f"{kept.lpddr_peak_gb} GB > {LPDDR_GB} GB. O_DIRECT holds none. "
                "Capacity check only."
            ),
        ),
        estimates=[
            f"One drive's sequential read, {DRIVE_SEQ_READ_GBPS:g} GB/s. Dell names no drive model.",
            f"The page-fault loader's pace, {MMAP_FAULT_GBPS:g} GB/s, chosen so the default is the trace's {TRACE_MAP_SECONDS} s.",
            f"Parallel readers reach {BUFFERED_PARALLEL_EFF:.0%} of what the drives stream.",
            f"The system keeps {OS_RESERVE_GB} GB of the LPDDR5X for itself.",
            "The stripe over four drives is a what-if: Dell's listed configuration mirrors two drives and leaves two on their own.",
            "Stage times and the model's size are the trace's, and illustrative.",
        ],
        source_label=(
            "Dell's product page lists four 4 TB M.2 2280 PCIe Gen5 x4 drives, "
            "RAID 1 on the first two and no RAID on the others (read 2026-12-19)."
        ),
        source_url=DELL_PAGE,
    )
