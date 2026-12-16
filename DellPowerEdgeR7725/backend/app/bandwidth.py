"""The bandwidth-limited view of the two memory tiers (TI-112).

The trace places pages for latency: hot pages in DIMMs, so few accesses cross
the link. A program limited by bandwidth wants both memories busy at once, so
its best split is a different one. This module is pure data built once from
the engine's own functions and placements; nothing here changes the trace.

Weighted interleave is the Linux memory policy that asks for a ratio of pages
per node. It arrived in Linux 6.9 (kernelnewbies.org/Linux_6.9); the weights
live in sysfs (admin-guide/mm/numa_memory_policy, read at 7.4.0-rc6). Dell's
CXL card guide lists Ubuntu 24.04.01 and does not mention it, and Ubuntu 24.04
ships kernel 6.8 (ubuntu.com/about/release-cycle).

The twin's reading, not measured: peak arithmetic only, the two sockets' DIMMs
treated as one pool, about 4 GB/s a lane on an assumed PCIe Gen5 link, and the
cards' own DIMMs taken not to bind.
"""

from __future__ import annotations

from fractions import Fraction

from .engine import (
    CXL_MODULES,
    DIMM_SLOTS,
    DIMM_USABLE_GB,
    SOCKETS,
    WORKLOAD_GB,
    best_share,
    cxl_access_share,
    cxl_bandwidth_gbps,
    dimm_bandwidth_gbps,
    mean_access_ns,
    mixed_ceiling,
    simulate,
)
from .leveling import L
from .models import BandwidthCurve, BandwidthMarker, CurveSample, SourceLink

# The chart's horizontal axis stops here; past the peak the curve only falls.
AXIS_MAX_PERCENT = 30
SAMPLE_STEP_PERCENT = 1.0

DIMM_GBPS = dimm_bandwidth_gbps(DIMM_SLOTS)
CXL_GBPS = cxl_bandwidth_gbps(CXL_MODULES)
PEAK_SHARE = best_share(DIMM_GBPS, CXL_GBPS)


def interleave_weights() -> list[int]:
    """Weights for the two DIMM nodes and the one CXL node, in the ratio of
    what each node can carry: the DIMMs' ceiling is split between two nodes."""
    per_node = Fraction(round(DIMM_GBPS * 10), SOCKETS * round(CXL_GBPS * 10))
    return [per_node.numerator] * SOCKETS + [per_node.denominator]


def _share_of(phase: str) -> float:
    s = next(x for x in simulate() if x.phase == phase)
    return cxl_access_share(s.hot_in_cxl_gb, s.resident_cxl_gb - s.hot_in_cxl_gb)


def _marker(marker_id: str, label: str, share: float) -> BandwidthMarker:
    if abs(share - PEAK_SHARE) < 1e-9:
        limit = "both"
    else:
        limit = "cards" if share > PEAK_SHARE else "dimms"
    return BandwidthMarker(
        id=marker_id,
        label=label,
        cxl_share_percent=round(100 * share, 1),
        ceiling_gbps=round(mixed_ceiling(share, DIMM_GBPS, CXL_GBPS), 1),
        mean_access_ns=mean_access_ns(share),
        limited_by=limit,
    )


def _build() -> BandwidthCurve:
    spill, tiered = _share_of("spill"), _share_of("tier")
    shares = sorted(
        {i * SAMPLE_STEP_PERCENT / 100
         for i in range(int(AXIS_MAX_PERCENT / SAMPLE_STEP_PERCENT) + 1)}
        | {PEAK_SHARE}
    )
    weights = interleave_weights()
    ratio = ", ".join(str(w) for w in weights)
    peak_pct = f"{100 * PEAK_SHARE:.1f}%"
    spill_gb = f"{mixed_ceiling(spill, DIMM_GBPS, CXL_GBPS):,.0f} GB/s"
    tiered_gb = f"{mixed_ceiling(tiered, DIMM_GBPS, CXL_GBPS):,.0f} GB/s"
    peak_gb = f"{DIMM_GBPS + CXL_GBPS:,.0f} GB/s"
    dimm_gb = f"{DIMM_GBPS:,.0f} GB/s"
    peak_ns, tiered_ns = mean_access_ns(PEAK_SHARE), mean_access_ns(tiered)
    # The most data that can be scanned evenly with the peak's share on CXL:
    # the rest of it has to fit in the usable DIMMs.
    largest = int(DIMM_USABLE_GB / (1 - PEAK_SHARE) + 1e-6)
    least_pct = f"{100 * (WORKLOAD_GB - DIMM_USABLE_GB) / WORKLOAD_GB:.1f}%"
    even_gb = f"{mixed_ceiling((WORKLOAD_GB - DIMM_USABLE_GB) / WORKLOAD_GB, DIMM_GBPS, CXL_GBPS):,.0f} GB/s"

    return BandwidthCurve(
        dimm_gbps=DIMM_GBPS,
        cxl_gbps=CXL_GBPS,
        combined_gbps=DIMM_GBPS + CXL_GBPS,
        samples=[
            CurveSample(
                cxl_share_percent=round(100 * s, 2),
                ceiling_gbps=round(mixed_ceiling(s, DIMM_GBPS, CXL_GBPS), 1),
            )
            for s in shares
        ],
        markers=[
            _marker("spill", "After the spill", spill),
            _marker("tiered", "After tiering", tiered),
            _marker("peak", "Both memories full", PEAK_SHARE),
        ],
        interleave_weights=weights,
        largest_scan_at_peak_gb=largest,
        shape_note=L(
            standard=(
                f"The ceiling rises from {dimm_gb} with nothing on the cards "
                f"to {peak_gb} when {peak_pct} of the traffic goes to them, "
                f"then falls as the four links fill first. Tiering leaves "
                f"{tiered_gb}. The spill leaves {spill_gb}, less than the "
                f"DIMMs could carry alone."
            ),
            novice=(
                f"Some programs are not waiting for one answer at a time. They "
                f"read a great deal of data at once, and what limits them is "
                f"how many gigabytes a second the memory can hand over. For "
                f"those, the cards can help, because they are a second road. "
                f"With about one request in ten ({peak_pct}) sent to the cards, "
                f"both roads are full and the most possible is {peak_gb}. Send "
                f"more and the narrow road to the cards holds everything up: "
                f"just after the spill the limit is {spill_gb}, worse than not "
                f"using the cards at all ({dimm_gb}). After tidying it is "
                f"{tiered_gb}."
            ),
            expert=(
                f"min(D/(1-s), C/s): peak {peak_gb} at s = {peak_pct}. Tiered "
                f"{tiered_gb}; spill {spill_gb}, card-bound, below DRAM alone."
            ),
        ),
        latency_note=L(
            standard=(
                f"The two goals disagree. At the split with the most bandwidth "
                f"the mean access latency is about {peak_ns} ns, higher than "
                f"the {tiered_ns} ns after tiering. A program that waits on "
                f"single accesses should keep the tiered placement."
            ),
            novice=(
                f"Faster in one way is slower in another. Using both roads to "
                f"the full moves the most data each second, but each single "
                f"request then takes about {peak_ns} billionths of a second on "
                f"average, against {tiered_ns} after tidying. A program that "
                f"asks for one small thing and waits for it is better off with "
                f"the tidy arrangement."
            ),
            expert=(
                f"Peak-bandwidth split: {peak_ns} ns mean, against {tiered_ns} "
                f"ns tiered."
            ),
        ),
        policy_note=L(
            standard=(
                f"Linux can be asked for a ratio with the weighted interleave "
                f"memory policy, added in Linux 6.9: weights of {ratio} for "
                f"nodes 0, 1 and 2 put {peak_pct} of new pages on the cards. A "
                f"program has to run under that policy, and pages already "
                f"placed do not move. Dell's card guide lists Ubuntu 24.04.01 "
                f"and does not mention the policy; Ubuntu 24.04 shipped with "
                f"kernel 6.8, older than 6.9, and this twin did not check "
                f"whether the policy was carried back."
            ),
            novice=(
                f"Linux, the operating system, has a setting called weighted "
                f"interleave that deals new pages of memory out to the three "
                f"groups like cards: {ratio}. That sends {peak_pct} of them to "
                f"the memory cards. It has to be switched on for the program, "
                f"it does not move data already in place, and it first appeared "
                f"in version 6.9 of Linux. Dell's guide for these cards lists "
                f"Ubuntu 24.04, which started with version 6.8, and says "
                f"nothing about the setting."
            ),
            expert=(
                f"MPOL_WEIGHTED_INTERLEAVE (6.9+), "
                f"/sys/kernel/mm/mempolicy/weighted_interleave weights {ratio}. "
                f"New allocations only. Ubuntu 24.04 GA is 6.8; backport not checked."
            ),
        ),
        scan_note=L(
            standard=(
                f"A split is only open to data that fits it. Reading all "
                f"{WORKLOAD_GB:,} GB evenly sends at least {least_pct} of the "
                f"traffic to the cards, because that much of it does not fit "
                f"in the DIMMs, and its ceiling is {even_gb}. An even scan can "
                f"sit at the peak only up to about {largest:,} GB. The "
                f"after-tiering point is the workload's own mix, nine accesses "
                f"in ten to the hot third, and not a full scan."
            ),
            novice=(
                f"There is a catch. The database holds {WORKLOAD_GB:,} "
                f"gigabytes and the memory sticks beside the processors have "
                f"room for {DIMM_USABLE_GB:,}. If a program reads every bit of "
                f"it equally, at least {least_pct} of the reading has to come "
                f"from the cards, so the limit is {even_gb} however the pages "
                f"are arranged. The best point on the chart is within reach "
                f"only if what is being read is no bigger than about "
                f"{largest:,} gigabytes. The point marked after tiering is for "
                f"the everyday mix, where a third of the data gets nine reads "
                f"in ten."
            ),
            expert=(
                f"Uniform scan of {WORKLOAD_GB:,} GB: s >= {least_pct}, "
                f"{even_gb}. Peak split reachable up to ~{largest:,} GB. The "
                f"tiered point is the 90/10 mix."
            ),
        ),
        assumption_note=L(
            standard=(
                "These are ceilings from peak figures, not measured speeds: "
                "24 channels of DDR5-6400, and about 4 GB/s a lane on four x8 "
                "links, assuming PCIe Gen5. The cards' own memory is assumed "
                "not to be the limit. Both sockets' DIMMs count as one pool; "
                "traffic between the sockets would lower the DIMM figure."
            ),
            novice=(
                "Every figure here is a best case worked out on paper, not "
                "something measured on this server. It assumes the cards' "
                "links run at the fifth generation of PCIe, the wiring they "
                "plug into, and that the sticks on the cards can keep up. It "
                "also treats the two processors' memory as one pool, although "
                "reaching across from one processor to the other would slow "
                "things further."
            ),
            expert=(
                "Peak arithmetic, not measured. Gen5 x8 assumed; card DRAM "
                "non-binding; one DRAM pool, no cross-socket penalty."
            ),
        ),
        sources=[
            SourceLink(
                label="Linux kernel docs: NUMA memory policy, weighted interleave",
                url="https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html",
            ),
            SourceLink(
                label="KernelNewbies: Linux 6.9, which added weighted interleave",
                url="https://kernelnewbies.org/Linux_6.9",
            ),
            SourceLink(
                label="Ubuntu release cycle (24.04 LTS kernel version)",
                url="https://ubuntu.com/about/release-cycle",
            ),
        ],
    )


BANDWIDTH_CURVE = _build()
