"""Use cases: two clusters built from the H710 and the A310, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` (enforced in ``tests/test_catalog.py``). Both are invented
buyers. Every quantity and outcome is illustrative, and the outcome numbers
are computed from the engine's own model so they cannot drift from the trace.
"""

from __future__ import annotations

from .curve import policy_bet
from .engine import chassis_raw_tb, pools
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_P = {p.id: p for p in pools()}
_H, _A = _P["h710"], _P["a310"]


# The archive-threshold case (DCI-235): the same policy at 180 and at 90 days.
_E180, _T180 = policy_bet(cold=180).curves
_E90, _T90 = policy_bet(cold=90).curves


def _n(v: float) -> str:
    return f"{v:,.0f}"


USE_CASES: list[UseCase] = [
    UseCase(
        id="cooling-archive",
        title="A research archive whose files cool but never move house",
        summary=(
            "Instrument data lands on flash, spends its working months on an "
            "H710 pool and its remaining years on an A310 pool, at one path "
            "throughout."
        ),
        narrative=[
            L(
                novice=(
                    "A research institute's instruments write large files every "
                    "day. For the first few weeks each file is read constantly "
                    "while people analyse it. After that it is opened now and "
                    "then, and after a year almost never, but it has to be kept "
                    "and it has to stay findable. The usual answer is two "
                    "systems: fast storage for new work and a separate archive "
                    "for old files. Then every old file has a new address, and "
                    "every script and catalogue entry that pointed at the old "
                    "address is wrong."
                ),
                standard=(
                    "Instrument data is hot for weeks, warm for months and cold "
                    "for years, and must stay findable throughout. Splitting it "
                    "across a working system and a separate archive gives every "
                    "aged file a second address, and breaks whatever recorded "
                    "the first."
                ),
                expert=(
                    "Hot for weeks, cold for years, always addressable. A "
                    "separate archive system changes every aged file's path."
                ),
            ),
            L(
                novice=(
                    "This build keeps everything in one OneFS cluster with three "
                    "node pools. A rule sends files older than thirty days to "
                    "the H710 pool, and another sends files nobody has opened "
                    "for six months to the A310 pool. The two pools hold the "
                    "same number of the same hard disks. The H710 pool has "
                    "twice the processor in each node, so it is the one that "
                    "keeps up when files are still being read. The A310 pool "
                    "has half the processor and is the cheaper place for files "
                    "that are only being kept. A file's address is the same in "
                    "all three pools. The trace in this twin follows one such "
                    "file."
                ),
                standard=(
                    "One cluster, three node pools, one file pool policy: age "
                    "past thirty days moves a file to the H710 pool, 180 days "
                    "without an access moves it to the A310 pool. Both pools "
                    "are one sixty-drive chassis. The H710's sixteen cores per "
                    "node let the disks be the limit; the A310's eight make the "
                    "processor the limit, which is an acceptable price for data "
                    "that is rarely read. The path is the same on every pool. "
                    "This is the twin's trace."
                ),
                expert=(
                    "One cluster, three pools, age and access-time rules. H710 "
                    "pool is disk-bound, A310 pool cpu-bound, path constant. "
                    "The trace is this build."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="node-platform", option_id="h710", qty=4,
                        rationale="One chassis of four nodes for data still being read."),
            UseCaseItem(category_id="node-platform", option_id="a310", qty=4,
                        rationale="One chassis of four nodes for data only being kept."),
            UseCaseItem(category_id="hdd-size", option_id="hdd-16tb", qty=120,
                        rationale="Sixty per chassis in both pools: the same disks on purpose."),
            UseCaseItem(category_id="front-end", option_id="fe-100gbe", qty=16,
                        rationale="Two ports on each of eight nodes."),
            UseCaseItem(category_id="back-end", option_id="be-100gbe", qty=16,
                        rationale="Carries each file when the policy moves it."),
            UseCaseItem(category_id="software", option_id="smartpools", qty=1,
                        rationale="The file pool policy that does the moving."),
        ],
        outcomes=[
            Stat(label="Path changes over the file's life", value="0"),
            Stat(label="H710 pool raw", value=f"{_n(_H.raw_tb)} TB"),
            Stat(label="A310 pool raw", value=f"{_n(_A.raw_tb)} TB"),
            Stat(label="Read ceiling on the H710 pool (illustrative)",
                 value=f"{_n(_H.read_mbps)} MB/s, bound by {_H.read_limiter}"),
            Stat(label="Read ceiling on the A310 pool (illustrative)",
                 value=f"{_n(_A.read_mbps)} MB/s, bound by {_A.read_limiter}"),
        ],
    ),
    UseCase(
        id="h-or-a",
        title="Choosing between H710 and A310 for the same petabyte",
        summary=(
            "A buyer with one capacity target finds the two products' capacity "
            "rows identical, and has to choose on something else."
        ),
        narrative=[
            L(
                novice=(
                    "A company needs about one and a half petabytes of space "
                    "for video and opens Dell's two product pages to compare. "
                    "The capacity rows are the same on both. Each chassis holds "
                    "sixty hard disks, in the same seven sizes, from 120 "
                    "terabytes to 1.4 petabytes. The cluster limits are the "
                    "same. The network ports are the same. If the buyer is "
                    "choosing by terabytes, there is nothing to choose."
                ),
                standard=(
                    "A buyer sizing about 1.4 PB compares the two pages and "
                    "finds every capacity row identical: sixty drives a chassis, "
                    "the same seven sizes, 120 TB to 1.4 PB, the same cluster "
                    "limits and ports. Terabytes do not separate the products."
                ),
                expert=(
                    "Capacity, cluster and port rows are identical across the "
                    "two pages. Terabytes do not decide it."
                ),
            ),
            L(
                novice=(
                    "What differs is the computer in each node: 16 cores and "
                    "192 gigabytes in the H710, 8 cores and 96 gigabytes in the "
                    "A310. So the real question is how often the data will be "
                    "read back, and how fast. If editors will pull footage from "
                    "this storage every day, the processor matters, and in this "
                    "twin's model the A310 pool reads at two thirds of the H710 "
                    "pool's speed on identical disks. If the footage is being "
                    "kept for the record and opened a few times a year, the "
                    "slower reads cost little, and the smaller node is the "
                    "sensible buy. The buyer can also take one chassis of each "
                    "and let a rule sort the files, which is the other use "
                    "case. The speeds are illustrative. Dell publishes none."
                ),
                standard=(
                    "The choice is processor and memory per spindle: 16 cores "
                    "and 192 GB against 8 and 96. That is a question about read "
                    "demand. In this twin's model one A310 chassis reads at "
                    f"{_n(_A.read_mbps)} MB/s against the H710's "
                    f"{_n(_H.read_mbps)} on the same sixty drives, because the "
                    "binding ceiling moves from disk to processor. Daily "
                    "production reads justify the H710; retention with rare "
                    "reads does not. Both rates are illustrative; Dell "
                    "publishes no throughput for either."
                ),
                expert=(
                    "The decision is compute per spindle against read demand. "
                    f"Model: {_n(_A.read_mbps)} against {_n(_H.read_mbps)} MB/s "
                    "per chassis, cpu-bound against disk-bound. Illustrative."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="node-platform", option_id="a310", qty=4,
                        rationale="Retention with rare reads: the smaller node is enough."),
            UseCaseItem(category_id="hdd-size", option_id="hdd-24tb", qty=60,
                        rationale=f"Sixty of the largest drive: {_n(chassis_raw_tb(24))} TB raw in one chassis."),
            UseCaseItem(category_id="cache-ssd", option_id="cache-1-6tb", qty=4,
                        rationale="At least one per node. Dell sets the real count from the drive size."),
            UseCaseItem(category_id="front-end", option_id="fe-25gbe", qty=8,
                        rationale="Above the disk ceiling already, so the cheaper ports cost nothing."),
            UseCaseItem(category_id="back-end", option_id="be-25gbe", qty=8,
                        rationale="Two links on each of four nodes."),
            UseCaseItem(category_id="software", option_id="onefs", qty=1,
                        rationale="The same OneFS either node would run."),
        ],
        outcomes=[
            Stat(label="Raw capacity, either product", value=f"{_n(chassis_raw_tb(24))} TB per chassis at 24 TB"),
            Stat(label="Cores per node", value=f"H710 {_H.cores_per_node}, A310 {_A.cores_per_node}"),
            Stat(label="Memory per node", value=f"H710 {_H.memory_gb} GB, A310 {_A.memory_gb} GB"),
            Stat(label="Model read ceiling per chassis (illustrative)",
                 value=f"H710 {_n(_H.read_mbps)} MB/s, A310 {_n(_A.read_mbps)} MB/s"),
        ],
    ),
    UseCase(
        id="archive-threshold",
        title="Should archive be 180 days or 90?",
        summary=(
            "The answer depends on how reads of a file die away, which the "
            "threshold does not tell you. Two illustrative read curves give "
            "opposite answers."
        ),
        narrative=[
            L(
                novice=(
                    "An administrator has a rule that sends a file to the "
                    "archive pool once nobody has opened it for 180 days, and "
                    "wonders whether 90 would do. It looks like a simple "
                    "setting. But the rule waits for a long silence, and "
                    "whether that silence ever comes depends on how people "
                    "use the file. This twin compares two made-up patterns. "
                    "In both, the file is read 400 times on its first day and "
                    "12 times on day 30. In one, interest then dies out. In "
                    "the other, a trickle of reads goes on for years."
                ),
                standard=(
                    "The archive rule fires after a stretch with no reads, so "
                    "its threshold only means something against a read curve. "
                    "The twin fits two through the trace's own first figures, "
                    "400 reads a day on day 0 and 12 on day 30: an "
                    "exponential that dies out and a long tail that does not."
                ),
                expert=(
                    "An access-age threshold is a bet on the read curve. Two "
                    "fits through (0, 400) and (30, 12): exponential and "
                    "hyperbolic."
                ),
            ),
            L(
                novice=(
                    "If interest dies out, the 180-day rule moves the file "
                    f"around day {_E180.archive_day} and the 90-day rule "
                    f"around day {_E90.archive_day}. Nobody is reading it by "
                    "then, so moving it sooner costs nothing and frees the "
                    "faster pool. If the trickle goes on, the file is never "
                    "left alone for even 90 days, so neither rule ever moves "
                    "it. It stays on the H710 pool, and its readers wait "
                    f"about {_T180.wait_hours:.0f} hours longer over three "
                    "years than they would have on flash. So look at how "
                    "often old files are really opened before choosing the "
                    "number. Both patterns are illustrations, not "
                    "measurements."
                ),
                standard=(
                    f"On the exponential, 180 days fires near day "
                    f"{_E180.archive_day} and 90 near day {_E90.archive_day}, "
                    "with almost no reads left to slow down, so 90 is the "
                    "better setting. On the long tail neither fires within "
                    "three years, and the cost sits in the first move: "
                    f"{_T180.wait_hours:.0f} hours of extra waiting on the "
                    f"H710 pool against {_E180.wait_hours:.1f}. Measure the "
                    "curve before tuning the rule. Both curves are "
                    "illustrative."
                ),
                expert=(
                    f"Exponential: fires near day {_E180.archive_day} or "
                    f"{_E90.archive_day}, so take 90. Long tail: neither "
                    "fires in three years. Illustrative curves."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="node-platform", option_id="h710", qty=4,
                        rationale="Where a file with a long tail stays, whichever threshold is set."),
            UseCaseItem(category_id="node-platform", option_id="a310", qty=4,
                        rationale="Where a file goes once its reads have really stopped."),
            UseCaseItem(category_id="software", option_id="smartpools", qty=1,
                        rationale="Holds the rule. An access-age rule also needs access time tracking, which is off by default."),
        ],
        outcomes=[
            Stat(label="180-day rule fires, exponential", value=f"about day {_E180.archive_day}"),
            Stat(label="90-day rule fires, exponential", value=f"about day {_E90.archive_day}"),
            Stat(label="Either rule, long tail", value="not within three years"),
            Stat(label="Extra waiting over three years (illustrative)",
                 value=f"{_E180.wait_hours:.1f} h exponential, {_T180.wait_hours:.1f} h long tail"),
        ],
    ),
]
