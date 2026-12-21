"""What OneFS protection costs by node count (DCI-394).

Pure (AST-checked like the engine). The trace counts raw terabytes. OneFS
protects each file with erasure coding whose stripe gets wider as nodes
join, so the share of raw space that holds file data grows with the
cluster. This module carries Dell's published layouts for +2d:1n, the level
Dell recommends, and prices the trace's own figures with them.

What is Dell's and what is the twin's:

* The layouts (6 + 2 at four nodes, 10 + 2 at six) and the overhead
  percentages are Dell's table, read 2026-12-18. Dell calls the percentages
  "a very rough guide" that varies "depending on quantities of small files".
* Every terabyte figure is this twin's arithmetic on its own illustrative
  cluster (400 TB raw at four nodes, 600 TB at six).
* Whether files already on disk are rewritten at the wider layout after
  nodes join is not settled by the Dell paper read for this module, so both
  outcomes are computed and neither is claimed. See ``RESTRIPE_NOTE``.
* The job hours are estimates on an assumed throughput, labelled as such.

``protection.py`` (DCI-008) prices durability and small files; this module
does not repeat either.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L

OVERHEAD_URL = "https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead"  # noqa: E501
JOB_ENGINE_URL = "https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1"
REPROTECT_BLOG_URL = "http://www.unstructureddatatips.com/onefs-re-protection-and-cluster-expansion/"

PROTECTION = "+2d:1n"

#: Dell's table, the [+2d:1n] column, exactly the rows it publishes:
#: nodes -> (data units, FEC units, Dell's overhead in its own rounding).
#: Rows 11, 13, 15, 17, 19 and 21 to 29 are not in the table and are not
#: interpolated here.
TABLE: dict[int, tuple[int, int, str]] = {
    3: (4, 2, "33%"),
    4: (6, 2, "25%"),
    5: (8, 2, "20%"),
    6: (10, 2, "17%"),
    7: (12, 2, "14%"),
    8: (14, 2, "12.5%"),
    9: (16, 2, "11%"),
    10: (16, 2, "11%"),
    12: (16, 2, "11%"),
    14: (16, 2, "11%"),
    16: (16, 2, "11%"),
    18: (16, 2, "11%"),
    20: (16, 2, "11%"),
    30: (16, 2, "11%"),
}

#: Estimate: how fast the cluster's background jobs write while clients are
#: served. Dell publishes no rate. Hours scale inversely with it.
BACKGROUND_GB_PER_S = 2.0

#: The share of a restripe that the trace's one rebalance state has done.
#: The engine draws that state halfway (its REBALANCE_FRACTION).
RESTRIPE_PROGRESS = 0.5


class Layout(NamedTuple):
    data: int
    fec: int

    @property
    def width(self) -> int:
        return self.data + self.fec

    @property
    def usable_share(self) -> float:
        return self.data / self.width

    @property
    def overhead_share(self) -> float:
        return self.fec / self.width

    @property
    def text(self) -> str:
        return f"{self.data} + {self.fec}"


def layout(nodes: int) -> Layout:
    """Dell's +2d:1n layout at ``nodes``. LookupError for a node count the
    table does not publish: nothing is interpolated."""
    if nodes not in TABLE:
        raise LookupError(f"Dell's table has no +2d:1n row for {nodes} nodes")
    data, fec, _ = TABLE[nodes]
    return Layout(data, fec)


def usable_share(nodes: int) -> float:
    return layout(nodes).usable_share


def on_disk_tb(file_tb: float, lay: Layout) -> float:
    """Raw terabytes that ``file_tb`` of large-file data takes at ``lay``."""
    return file_tb * lay.width / lay.data


def file_tb(disk_tb: float, lay: Layout) -> float:
    """File data inside ``disk_tb`` of raw space written at ``lay``."""
    return disk_tb * lay.data / lay.width


def autobalance_moved_tb(used_tb: float, old_nodes: int, new_nodes: int) -> float:
    """Raw terabytes that land on the new nodes when ``used_tb`` is spread
    evenly over ``new_nodes`` identical nodes. An upper figure: Dell says
    AutoBalance stops "within a 5 percent delta across nodes"."""
    if not 0 < old_nodes <= new_nodes:
        raise ValueError("a cluster grows from a positive node count")
    return used_tb * (new_nodes - old_nodes) / new_nodes


def job_hours(written_tb: float, gb_per_s: float = BACKGROUND_GB_PER_S) -> float:
    """Hours to write ``written_tb`` (decimal TB) at ``gb_per_s``. An
    estimate: the rate is assumed, and reading is not counted."""
    if gb_per_s <= 0:
        raise ValueError("throughput must be positive")
    return written_tb * 1000.0 / gb_per_s / 3600.0


class TraceStep(NamedTuple):
    """The five figures of one trace state this module prices."""

    step: int
    nodes: int
    capacity_tb: float
    used_percent: float
    rebalancing: bool


class LedgerRow(NamedTuple):
    step: int
    nodes: int
    raw_tb: float
    layout: Layout | None          # the pool's layout at this node count
    usable_tb: float               # raw x the pool layout's usable share
    file_tb: float                 # file data held, whatever its layout
    on_disk_tb: float              # raw space that data takes as laid out
    used_percent: float            # on_disk / raw, unrounded
    protection_tb: float           # on_disk - file
    stale_file_tb: float           # file data still at a narrower layout
    holds_as_laid_out_tb: float    # file_tb + what the free space takes at the pool layout
    reprotected: bool              # every file sits at the pool's layout


def ledger(steps: list[TraceStep], reprotect: bool = False) -> list[LedgerRow]:
    """Price the trace's raw figures, step by step.

    The trace gives raw space used. Data that arrives is written at the
    pool's layout at that moment, which is what Dell's table describes. Files
    already on disk keep their layout unless ``reprotect`` is set; then the
    rebalance state has rewritten ``RESTRIPE_PROGRESS`` of them at the wider
    layout and the state after it has rewritten all of them.

    With ``reprotect`` false the raw figures are the trace's own, to the
    terabyte: that is the outcome the default trace's 54% assumes.
    """
    held: dict[Layout, float] = {}     # file TB by the layout it sits at
    rows: list[LedgerRow] = []
    prev_raw_used = 0.0
    restripe_seen = False
    for s in steps:
        if s.nodes == 0:
            rows.append(LedgerRow(s.step, 0, 0.0, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, False))
            continue
        pool = layout(s.nodes)
        raw_used = s.capacity_tb * s.used_percent / 100.0
        arrived = raw_used - prev_raw_used      # raw TB the trace added here
        prev_raw_used = raw_used
        if arrived > 0:
            held[pool] = held.get(pool, 0.0) + file_tb(arrived, pool)
        elif arrived < 0:
            raise ValueError("the trace never deletes data")
        if reprotect:
            stale = [lay for lay in held if lay != pool]
            if s.rebalancing and stale:
                restripe_seen = True
                for lay in stale:
                    moved = held[lay] * RESTRIPE_PROGRESS
                    held[lay] -= moved
                    held[pool] = held.get(pool, 0.0) + moved
            elif restripe_seen and stale:
                for lay in stale:
                    held[pool] = held.get(pool, 0.0) + held.pop(lay)
        files = sum(held.values())
        disk = sum(on_disk_tb(v, lay) for lay, v in held.items())
        stale_tb = sum(v for lay, v in held.items() if lay != pool)
        rows.append(LedgerRow(
            step=s.step, nodes=s.nodes, raw_tb=s.capacity_tb, layout=pool,
            usable_tb=s.capacity_tb * pool.usable_share,
            file_tb=files, on_disk_tb=disk,
            used_percent=100.0 * disk / s.capacity_tb,
            protection_tb=disk - files, stale_file_tb=stale_tb,
            holds_as_laid_out_tb=files + file_tb(s.capacity_tb - disk, pool),
            reprotected=stale_tb == 0.0,
        ))
    return rows


class Expansion(NamedTuple):
    """The expansion priced both ways, from the state just before it."""

    old_nodes: int
    new_nodes: int
    old_layout: Layout
    new_layout: Layout
    raw_before_tb: float
    raw_after_tb: float
    usable_before_tb: float
    usable_after_tb: float            # every file at the new layout
    usable_if_layout_stayed_tb: float  # every file, new ones too, at the old one
    file_tb: float
    kept_on_disk_tb: float
    kept_percent: float
    reprotected_on_disk_tb: float
    reprotected_percent: float
    freed_tb: float
    moved_tb: float                    # AutoBalance alone, even spread
    rewritten_tb: float                # full rewrite at the new layout
    write_ratio: float
    moved_hours: float
    rewritten_hours: float
    gb_per_s: float


def expansion(before: TraceStep, after: TraceStep,
              gb_per_s: float = BACKGROUND_GB_PER_S) -> Expansion:
    """Price nodes joining: ``before`` is the last state at the old node
    count, ``after`` the first at the new one, with no data added between."""
    old, new = layout(before.nodes), layout(after.nodes)
    disk = before.capacity_tb * before.used_percent / 100.0
    files = file_tb(disk, old)
    rewritten = on_disk_tb(files, new)
    moved = autobalance_moved_tb(disk, before.nodes, after.nodes)
    return Expansion(
        old_nodes=before.nodes, new_nodes=after.nodes, old_layout=old, new_layout=new,
        raw_before_tb=before.capacity_tb, raw_after_tb=after.capacity_tb,
        usable_before_tb=before.capacity_tb * old.usable_share,
        usable_after_tb=after.capacity_tb * new.usable_share,
        usable_if_layout_stayed_tb=after.capacity_tb * old.usable_share,
        file_tb=files, kept_on_disk_tb=disk,
        kept_percent=100.0 * disk / after.capacity_tb,
        reprotected_on_disk_tb=rewritten,
        reprotected_percent=100.0 * rewritten / after.capacity_tb,
        freed_tb=disk - rewritten, moved_tb=moved, rewritten_tb=rewritten,
        write_ratio=rewritten / moved,
        moved_hours=job_hours(moved, gb_per_s),
        rewritten_hours=job_hours(rewritten, gb_per_s),
        gb_per_s=gb_per_s,
    )


# --- Prose ---------------------------------------------------------------

INTRO = L(
    standard=(
        "The trace counts raw terabytes. OneFS spends part of every stripe on "
        "protection (forward error correction, FEC), and at +2d:1n, the level "
        "Dell recommends, the stripe gets wider as nodes join: 6 data units "
        "and 2 of protection at four nodes, 10 and 2 at six. So a quarter of "
        "the four-node cluster's raw space is protection, and a sixth of the "
        "six-node cluster's. Adding nodes adds capacity and also makes each "
        "terabyte cheaper to protect."
    ),
    novice=(
        "The numbers in the trace count every terabyte of disk in the "
        "cluster. Not all of it can hold your files. OneFS cuts each file "
        "into pieces and adds extra pieces that can rebuild any that are "
        "lost. Those extra pieces are the protection. With four nodes, 2 "
        "pieces in every 8 are protection, so a quarter of the disk space "
        "goes to keeping files safe. With six nodes, 2 pieces in every 12 "
        "are protection, which is a sixth. The cluster still survives the "
        "same failures. So a bigger cluster gives you more disk and also "
        "lets a larger share of that disk hold files."
    ),
    plain=(
        "The trace shows raw capacity: every terabyte of disk. Some of it "
        "holds protection, the extra pieces OneFS writes so a lost drive or "
        "node can be rebuilt. At the protection level Dell recommends, a "
        "four-node cluster writes 6 pieces of file and 2 of protection, and "
        "a six-node cluster writes 10 and 2. Protection takes 25% of the "
        "space at four nodes and about 17% at six. More nodes means more "
        "disk and a smaller share of it spent on protection."
    ),
    technical=(
        "Trace capacity is raw. At +2d:1n (Dell's recommended level) the FEC "
        "layout follows node count: 6 + 2 at four nodes (25% overhead), "
        "10 + 2 at six (17%), capped at 16 + 2 from nine nodes. Usable share "
        "of raw therefore rises with the cluster: 75% at four nodes, 83% at "
        "six, 89% at nine and beyond."
    ),
    expert=(
        "Raw in the trace. +2d:1n: 6 + 2 at four nodes, 10 + 2 at six, "
        "16 + 2 from nine. Usable 75%, 83%, 89%."
    ),
)

GUIDE_NOTE = L(
    standard=(
        "The layouts and percentages are Dell's table for large files. Dell "
        "calls the percentages a very rough guide that varies with the "
        "number of small files: a file of 128 KiB or less is mirrored, not "
        "striped, and costs more. The Protection odds page prices that."
    ),
    novice=(
        "The pieces-and-percentages table comes from Dell, and Dell says it "
        "is only a rough guide. It describes big files. Small files are "
        "protected a different way: OneFS keeps whole extra copies of them, "
        "which takes more space. The Protection odds page shows how much."
    ),
    plain=(
        "The table is Dell's and describes large files. Dell says the "
        "percentages are a very rough guide. Small files (128 KiB or less) "
        "are stored as several full copies, so they cost more than the "
        "table shows. See the Protection odds page."
    ),
    technical=(
        "Dell's table, large-file FEC only, labelled by Dell a very rough "
        "guide. Files at or under 128 KiB are mirrored at higher overhead; "
        "the Protection odds page models them."
    ),
    expert=(
        "Dell's table; a rough guide. Large-file FEC only; small files "
        "mirror. See Protection odds."
    ),
)

RESTRIPE_NOTE = L(
    standard=(
        "Dell's Job Engine paper says that after a node joins, the MultiScan "
        "job runs AutoBalance, which balances free space and brings the "
        "nodes within 5 percent of each other. It does not say whether a "
        "file already on disk is rewritten at the wider layout. A 2020 blog "
        "post by the Dell engineer who wrote the overhead article lists a "
        "restriper goal that changes protection \"if the current cluster "
        "state allows wider striping\", and says the rebalance goal covers "
        "it. The twin does not claim either outcome: the default trace "
        "keeps existing files at 6 + 2, which is what its 54% means, and "
        "the other trace rewrites them at 10 + 2."
    ),
    novice=(
        "What happens to the files that were already there when the cluster "
        "grows? Dell's paper on background jobs says a job called "
        "AutoBalance runs after a node joins and evens out the free space, "
        "until the nodes are within 5 percent of each other. It does not "
        "say whether old files are rewritten in the new, cheaper pattern. A "
        "blog post from 2020, by the Dell engineer who wrote the table, "
        "suggests they can be. Because Dell's paper does not settle it, "
        "this page shows both. The first story leaves old files in their "
        "four-node pattern, and that is where the 54% comes from. The "
        "second story rewrites them in the six-node pattern."
    ),
    plain=(
        "Dell's Job Engine paper says AutoBalance runs after a node joins "
        "and balances free space to within 5 percent across nodes. It does "
        "not say whether files already on disk are rewritten at the wider "
        "layout. A 2020 blog post by the Dell engineer behind the overhead "
        "table says the restriper can change protection when the cluster "
        "allows wider striping, and that rebalancing includes that. The "
        "twin shows both outcomes and claims neither. The default trace "
        "keeps old files at 6 + 2 (its 54%); the other rewrites them at "
        "10 + 2."
    ),
    technical=(
        "Dell's Job Engine paper: MultiScan runs AutoBalance after a group "
        "change that adds a device; AutoBalance balances free space to "
        "within a 5 percent delta. It is silent on widening existing "
        "stripes. A 2020 post by the overhead article's Dell author "
        "describes a reprotect goal that widens striping where cluster "
        "state allows, implied by the rebalance goal. Both outcomes are "
        "modelled; neither is asserted. Default trace: existing files stay "
        "6 + 2 (54%). Alternative: rewritten at 10 + 2."
    ),
    expert=(
        "Job Engine paper: MultiScan runs AutoBalance on node add, free "
        "space to within 5 percent; silent on widening existing stripes. "
        "The author's 2020 blog implies rebalance also reprotects wider. "
        "Both modelled, neither asserted."
    ),
)

HOURS_NOTE = (
    "Estimates. The twin assumes background jobs write 2 GB/s while clients "
    "are served; Dell publishes no rate. AutoBalance is counted as the data "
    "that lands on the new nodes when everything is spread evenly, and the "
    "rewrite as every stripe written again in full, which is the most it "
    "could cost. Hours scale inversely with the assumed rate; the ratio "
    "between the two jobs does not depend on it."
)
