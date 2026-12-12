"""Pure bandwidth engine for the Dell PowerEdge R7725xd.

``simulate()`` follows one storage node through a read-heavy client burst, a
drive failure and its rebuild, keeping a ledger of GB/s at three places: the
drives, their PCIe links, and the network. No FastAPI, no IO, no timers, no
randomness; the frontend owns the playback clock.

The one idea is **the drives outrun the wire**. Twenty-four Gen5 drives can
deliver more than three times what 800 GbE can carry, so a storage node is
held back by its network, and the drive bandwidth left over is what a rebuild
spends inside the box.

Sourced (see anatomy.py): 24 front U.2 Gen5 bays and the 800 GbE per node
(Dell); the 14 GB/s rated read and 15.36 TB of the drive used here (Micron
9550 PRO, as quoted by StorageReview's review of this server; which drives
Dell ships was not confirmed from Dell). Illustrative: the client demand, the
8+2 erasure code, the network rebuild's share of the wire, and every time.
A rebuild here is bounded by bandwidth only: processor and memory cost of the
arithmetic, and any throttle the software applies, are not modelled.
"""

from __future__ import annotations

from .bandwidth import (
    degraded_read_extra_gbps,
    drive_side_gbps,
    drive_to_wire_ratio,
    local_rebuild_gbps,
    rebuild_time_h,
    wire_gbps,
)
from .lanes import DRIVES
from .leveling import L
from .models import BandwidthState

__all__ = [
    "DRIVES", "PER_DRIVE_GBPS", "DRIVE_TB", "NIC_COUNT", "NIC_GBE", "WIRE_GBE",
    "WIRE_GBPS", "DATA_SHARDS", "PARITY_SHARDS", "CLIENT_DEMAND_GBPS",
    "NETWORK_REBUILD_GBPS", "LOCAL", "NETWORK", "simulate", "rebuild_hours",
]

PER_DRIVE_GBPS = 14.0          # Micron 9550 PRO rated sequential read
DRIVE_TB = 15.36
NIC_COUNT, NIC_GBE = 2, 400    # illustrative cards that add up to Dell's figure
WIRE_GBE = NIC_COUNT * NIC_GBE
WIRE_GBPS = wire_gbps(WIRE_GBE)  # 100 GB/s

DATA_SHARDS, PARITY_SHARDS = 8, 2     # illustrative erasure code on this node
CLIENT_BURST_GBPS = 60.0              # illustrative
CLIENT_DEMAND_GBPS = 150.0            # illustrative: more than the wire
NETWORK_REBUILD_GBPS = 25.0           # illustrative: a quarter of the wire

LOCAL, NETWORK = "local", "network"

_DRIVE_IDS = [f"u2-bay-{i}" for i in range(DRIVES)]
FAILED_BAY = "u2-bay-13"
_NICS = ["nic-1", "nic-2"]
_PLATFORM = ["psu-1", "psu-2", "idrac", "fans", "epyc-cpu1", "epyc-cpu2"]
_DIMMS = ["dimms-cpu1", "dimms-cpu2"]


def rebuild_hours(mode: str) -> float:
    """Hours to restore one failed drive's worth of data, by bandwidth alone."""
    if mode == NETWORK:
        return rebuild_time_h(DRIVE_TB, NETWORK_REBUILD_GBPS)
    survivors = drive_side_gbps(DRIVES - 1, PER_DRIVE_GBPS)
    extra = degraded_read_extra_gbps(WIRE_GBPS, DRIVES, DATA_SHARDS)
    return rebuild_time_h(DRIVE_TB, local_rebuild_gbps(survivors - WIRE_GBPS - extra, DATA_SHARDS))


def _state(step: int, *, healthy: int, client: float, extra: float = 0.0,
           rebuild_reads: float = 0.0, rebuild: float = 0.0, on_wire: float = 0.0,
           rebuilt: float = 0.0, **kw) -> BandwidthState:
    """One step, with every ledger figure derived from the traffic so no step
    can state them independently."""
    side = drive_side_gbps(healthy, PER_DRIVE_GBPS)
    link = drive_side_gbps(healthy, float("inf"))  # the links' own ceiling
    # Reads off flash: what clients take from this node's drives, the extra
    # reads to cover the missing one, and the rebuild's.
    reads = client + extra + rebuild_reads
    # Bytes crossing the drive links: the reads, plus rebuilt data written back.
    return BandwidthState(
        step=step,
        healthy_drives=healthy,
        client_gbps=round(client, 1),
        drive_read_gbps=round(reads, 1),
        drive_side_gbps=round(side, 1),
        pcie_gbps=round(reads + rebuild, 1),
        pcie_ceiling_gbps=round(link, 1),
        wire_gbps=round(client + on_wire, 1),
        wire_ceiling_gbps=round(WIRE_GBPS, 1),
        rebuild_gbps=round(rebuild, 1),
        rebuild_gbps_on_wire=round(on_wire, 1),
        headroom_gbps=round(side - reads, 1),
        drive_to_wire_ratio=round(drive_to_wire_ratio(side, WIRE_GBPS), 2),
        rebuilt_percent=rebuilt,
        **kw,
    )


def simulate(rebuild_mode: str = LOCAL) -> list[BandwidthState]:
    """The trace. ``rebuild_mode`` is ``local`` (the data is erasure-coded on
    this node) or ``network`` (it is copied back from another node)."""
    if rebuild_mode not in (LOCAL, NETWORK):
        raise ValueError(f"unknown rebuild mode {rebuild_mode!r}")
    local = rebuild_mode == LOCAL

    survivors = drive_side_gbps(DRIVES - 1, PER_DRIVE_GBPS)
    extra = degraded_read_extra_gbps(WIRE_GBPS, DRIVES, DATA_SHARDS) if local else 0.0
    if local:
        rebuild_reads = survivors - WIRE_GBPS - extra
        rebuilt_rate = local_rebuild_gbps(rebuild_reads, DATA_SHARDS)
        on_wire, client = 0.0, WIRE_GBPS
    else:
        rebuild_reads = 0.0
        rebuilt_rate = on_wire = NETWORK_REBUILD_GBPS
        client = WIRE_GBPS - on_wire
    seconds = round(rebuild_hours(rebuild_mode) * 3600)
    drive_lit = [d for d in _DRIVE_IDS if d != FAILED_BAY]

    rebuild_text = L(
        novice=(
            "The server now remakes the data that was on the broken drive. It "
            "does this from pieces already on the other 23 drives, using the "
            "spare reading speed they have. Nothing extra goes over the "
            "network, so the people reading data still get the full network."
        ),
        standard=(
            "The node rebuilds the lost drive from the erasure-coded pieces on "
            "the other 23 (8 data + 2 parity, illustrative). Each rebuilt byte "
            "costs eight bytes read, so the rebuild takes all the drive "
            "bandwidth the clients do not need and still puts nothing on the "
            "wire."
        ),
        expert="Local EC 8+2 rebuild on the headroom: read fan-in 8, 0 GB/s on the wire.",
    ) if local else L(
        novice=(
            "This time the lost data has copies on another server, so it has "
            "to come back over the network. Every bit of network the copying "
            "takes is network the people reading data do not get."
        ),
        standard=(
            "The data is copied back from another node, so the rebuild arrives "
            "over the wire. It takes 25 GB/s of the 100 (illustrative), and "
            "the clients get exactly that much less."
        ),
        expert="Network re-copy at 25 GB/s: client share 100 to 75 GB/s.",
    )

    return [
        _state(
            0, healthy=DRIVES, client=0, phase="idle", label="Twenty-four drives, idle",
            description=L(
                novice=(
                    "This is a storage server. Across its front sit 24 fast "
                    "flash drives. Together they could hand out data about "
                    "three times faster than the server's network connection "
                    "can carry it away. Nothing is being asked of it yet."
                ),
                standard=(
                    "A 2U R7725xd holding 24 Gen5 U.2 drives, no requests yet. "
                    "At the drives' rated 14 GB/s each they could read 336 "
                    "GB/s; two 400 GbE cards can carry 100 GB/s. The ratio is "
                    "fixed by what is installed, before a byte moves."
                ),
                expert="Idle. Drive side 336 GB/s, links 378, wire 100: ratio 3.36.",
            ),
            active_regions=_PLATFORM, failed_regions=[], elapsed_seconds=0,
        ),
        _state(
            1, healthy=DRIVES, client=CLIENT_BURST_GBPS, phase="client-burst",
            label="Clients start reading",
            description=L(
                novice=(
                    "Other computers start asking for data. The drives read it "
                    "and the network cards send it. Both have plenty to spare."
                ),
                standard=(
                    "A read-heavy burst arrives: 60 GB/s. The drives deliver "
                    "it from a fraction of their capability and the wire is "
                    "not yet full."
                ),
                expert="60 GB/s served; nothing saturated.",
            ),
            active_regions=_PLATFORM + _DIMMS + _DRIVE_IDS + _NICS, failed_regions=[],
            elapsed_seconds=10,
        ),
        _state(
            2, healthy=DRIVES, client=WIRE_GBPS, phase="saturate",
            label="The wire is full and the drives are not",
            description=L(
                novice=(
                    "The other computers ask for even more, 150 gigabytes a "
                    "second. The server can only send 100, because that is all "
                    "its network connection carries. The drives could read "
                    "much more than that; the extra speed has nowhere to go."
                ),
                standard=(
                    "Demand rises to 150 GB/s and the node serves 100: the "
                    "network is the limit. The drives are reading under a "
                    "third of what they could. 236 GB/s of drive bandwidth is "
                    "spare, and no client can reach it."
                ),
                expert="Wire-bound at 100 GB/s; 236 GB/s of drive headroom stranded.",
            ),
            active_regions=_PLATFORM + _DIMMS + _DRIVE_IDS + _NICS, failed_regions=[],
            elapsed_seconds=60, cycle_cost=3,
        ),
        _state(
            3, healthy=DRIVES - 1, client=WIRE_GBPS, extra=extra, phase="drive-fail",
            label="One drive fails",
            description=L(
                novice=(
                    "One drive breaks. The other 23 are still far faster than "
                    "the network, so the people reading data notice nothing."
                ),
                standard=(
                    "A drive fails. The other 23 can still read 322 GB/s, more "
                    "than three times the wire, so clients get the same 100 "
                    "GB/s. " + (
                        "Reads that fall on the missing drive are worked out "
                        "from eight others, which costs about 29 GB/s of extra "
                        "drive reads." if local else
                        "Reads of the missing data are answered by the node "
                        "that holds its copy."
                    )
                ),
                expert=(
                    "23/24 drives, 322 GB/s; degraded reads +29 GB/s, client flat."
                    if local else "23/24 drives, 322 GB/s; replica serves the gap."
                ),
            ),
            active_regions=_PLATFORM + _DIMMS + drive_lit + _NICS,
            failed_regions=[FAILED_BAY], elapsed_seconds=120,
        ),
        _state(
            4, healthy=DRIVES - 1, client=client, extra=extra,
            rebuild_reads=rebuild_reads, rebuild=rebuilt_rate, on_wire=on_wire,
            phase="rebuild",
            label="Rebuild inside the box" if local else "Rebuild over the network",
            description=rebuild_text,
            active_regions=_PLATFORM + _DIMMS + drive_lit + (_NICS if client else []),
            failed_regions=[FAILED_BAY], elapsed_seconds=130, cycle_cost=6,
        ),
        _state(
            5, healthy=DRIVES - 1, client=WIRE_GBPS, rebuilt=100.0, phase="steady",
            label="Whole again on 23 drives",
            description=L(
                novice=(
                    "All the data is safe again, spread over the 23 good "
                    "drives. The broken one can be swapped when someone "
                    "gets to it."
                ),
                standard=(
                    "Every stripe is whole again on the 23 remaining drives, "
                    "using spare capacity, and the failed drive waits for a "
                    "technician. The node is still limited by its network."
                ),
                expert="Protection restored on 23 drives; still wire-bound.",
            ),
            active_regions=_PLATFORM + _DIMMS + drive_lit + _NICS,
            failed_regions=[FAILED_BAY], elapsed_seconds=130 + seconds, cycle_cost=2,
        ),
    ]
