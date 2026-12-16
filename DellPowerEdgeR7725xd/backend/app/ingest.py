"""The write path of one storage node: ``simulate_ingest`` (pure).

Reads cross the wire once. A write kept on two nodes crosses it twice, so a
node on one shared network takes writes at half the rate it serves reads.

**The path drawn is an assumption, not a named product's.** The node a client
writes to keeps one copy and forwards the others to peers, and every node in
the cluster is equally busy, so what a node sends on it also receives. If the
client wrote every copy itself the ceiling would be the same and nothing would
be sent between nodes. No page read for this twin says which way the software
on this server does it.

Illustrative: the write demand, the two or three copies, the second 800 GbE
for the replica network, and every time. Bandwidth only: acknowledgements,
metadata, journals, write amplification, processor cost and reads arriving at
the same moment are not modelled.
"""

from __future__ import annotations

from .bandwidth import drive_side_gbps, write_ceiling_gbps
from .engine import DRIVES, DRIVE_TB, WIRE_GBPS, _DIMMS, _DRIVE_IDS, _NICS, _PLATFORM
from .leveling import L
from .models import IngestState

__all__ = [
    "PER_DRIVE_WRITE_GBPS", "BURST_GBPS", "DEMAND_GBPS", "COPIES", "SHARED",
    "SEPARATE", "NETWORKS", "client_write_ceiling_gbps", "hours_to_fill",
    "simulate_ingest",
]

#: "Up to 10,000 MB/s", StorageReview's review of this server (read through a
#: summariser). Micron's product brief was seen in a search excerpt giving
#: 9,000 MB/s for the 15.36 TB model, and refused the fetch.
PER_DRIVE_WRITE_GBPS = 10.0
BURST_GBPS = 20.0    # illustrative
DEMAND_GBPS = 150.0  # illustrative: the same as the read demand

COPIES = (2, 3)
SHARED, SEPARATE = "shared", "separate"
NETWORKS = (SHARED, SEPARATE)

# The other x16 slots stand in for the replica network's cards.
_REPLICA_CARDS = "pcie-slots"


def client_write_ceiling_gbps(copies: int, network: str) -> float:
    """The network's ceiling, or the drives' if that is lower."""
    wire = write_ceiling_gbps(WIRE_GBPS, copies, network == SHARED)
    return min(wire, drive_side_gbps(DRIVES, PER_DRIVE_WRITE_GBPS) / copies)


def hours_to_fill(copies: int, network: str) -> float:
    """Hours to fill the node's raw capacity at the write ceiling."""
    stored = client_write_ceiling_gbps(copies, network) * copies
    return DRIVES * DRIVE_TB * 1000 / stored / 3600


def _state(step: int, *, copies: int, network: str, client: float, **kw) -> IngestState:
    """One step. Every network and drive figure follows from the client writes."""
    shared = network == SHARED
    replica = client * (copies - 1)  # received from peers, and sent to them
    drive = client * copies
    drive_ceiling = drive_side_gbps(DRIVES, PER_DRIVE_WRITE_GBPS)
    return IngestState(
        step=step,
        client_write_gbps=round(client, 1),
        replica_gbps=round(replica, 1),
        wire_in_gbps=round(client + (replica if shared else 0), 1),
        wire_out_gbps=round(replica if shared else 0, 1),
        replica_net_in_gbps=round(0 if shared else replica, 1),
        replica_net_out_gbps=round(0 if shared else replica, 1),
        wire_ceiling_gbps=round(WIRE_GBPS, 1),
        drive_write_gbps=round(drive, 1),
        drive_write_ceiling_gbps=round(drive_ceiling, 1),
        drive_write_percent=round(100 * drive / drive_ceiling, 1),
        **kw,
    )


def simulate_ingest(copies: int = 2, network: str = SHARED) -> list[IngestState]:
    """The write trace for ``copies`` copies on a ``shared`` or ``separate``
    replica network."""
    if copies not in COPIES:
        raise ValueError(f"copies must be one of {COPIES}, not {copies!r}")
    if network not in NETWORKS:
        raise ValueError(f"unknown network {network!r}")
    shared = network == SHARED
    ceiling = client_write_ceiling_gbps(copies, network)
    rate = f"{round(ceiling, 1):g}"  # 50, 33.3, 100
    n = {2: "two", 3: "three"}[copies]
    times = {2: "twice", 3: "three times"}[copies]
    others = {2: "one more copy", 3: "two more copies"}[copies]
    peers = ceiling * (copies - 1)
    drive = ceiling * copies
    percent = 100 * drive / drive_side_gbps(DRIVES, PER_DRIVE_WRITE_GBPS)
    lit = _PLATFORM + _DIMMS + _DRIVE_IDS + _NICS + ([] if shared else [_REPLICA_CARDS])

    if shared:
        full = L(
            novice=(
                f"Other computers want to store data as fast as they can. "
                f"Every piece is kept {times}, on different servers, and "
                f"all of it uses the same network connection. So for every "
                f"piece a computer sends, this server's connection takes in "
                f"{n} pieces. It can store new data at {rate} "
                f"gigabytes a second, not the 100 it can hand out."
            ),
            standard=(
                f"{n.capitalize()} copies over the same network. The node "
                f"takes {rate} GB/s from clients and {peers:.1f} GB/s "
                f"of its peers' copies, and together they fill the 100 GB/s "
                f"in. It sends {peers:.1f} GB/s of copies out. Reads reach "
                f"100 GB/s; writes reach {rate}."
            ),
            expert=(
                f"{copies} copies, shared net: W = 100/{copies} = "
                f"{rate} GB/s; in 100, out {peers:.1f}."
            ),
        )
    else:
        full = L(
            novice=(
                f"Here the copies between servers have a second network of "
                f"their own, as big as the first. The server can now store "
                f"new data at {rate} gigabytes a second. That takes "
                f"two more network cards."
            ),
            standard=(
                f"{n.capitalize()} copies, with the copies on a second 800 GbE "
                f"of their own. Clients send {rate} GB/s on the front "
                f"network; {peers:.1f} GB/s of copies goes each way on the "
                f"back one. The price is two more 400 GbE cards, in slots "
                f"whose lanes this twin has not shown to exist."
            ),
            expert=(
                f"{copies} copies, separate replica net: W = {rate} "
                f"GB/s; back net {peers:.1f} each way."
            ),
        )

    return [
        _state(
            0, copies=copies, network=network, client=0, phase="idle",
            label="Ready to take writes",
            description=L(
                novice=(
                    f"Now the data goes the other way: other computers store "
                    f"it here. To survive a server failing, the storage "
                    f"software keeps every piece {times}, each on a "
                    f"different server. Nothing has been sent yet."
                ),
                standard=(
                    f"The same node taking writes, in a cluster that keeps "
                    f"{n} copies of every byte on different nodes. This is a "
                    f"different layout from the rebuild scenario's erasure "
                    f"code inside one node."
                ),
                expert=f"Ingest, {copies}x across nodes. Idle.",
            ),
            active_regions=_PLATFORM, failed_regions=[], elapsed_seconds=0,
        ),
        _state(
            1, copies=copies, network=network, client=BURST_GBPS, phase="write-burst",
            label="Writes arrive, and copies move between nodes",
            description=L(
                novice=(
                    f"Writes start arriving at {BURST_GBPS:.0f} gigabytes a "
                    f"second. The server keeps one copy and sends {others} to "
                    f"other servers, while they send theirs to it."
                ),
                standard=(
                    f"Clients write {BURST_GBPS:.0f} GB/s to this node. It keeps "
                    f"one copy and forwards {others} to peers (the path assumed "
                    f"here), and receives {BURST_GBPS * (copies - 1):.0f} GB/s "
                    f"of theirs."
                ),
                expert=(
                    f"{BURST_GBPS:.0f} GB/s client, {BURST_GBPS * (copies - 1):.0f} "
                    f"peer each way (forwarding assumed)."
                ),
            ),
            active_regions=lit, failed_regions=[], elapsed_seconds=10,
        ),
        _state(
            2, copies=copies, network=network, client=ceiling, phase="wire-full",
            label=("The wire is full at half the read rate" if shared and copies == 2
                   else "The wire is full at a third of the read rate" if shared
                   else "The write ceiling with a replica network"),
            description=full,
            active_regions=lit, failed_regions=[], elapsed_seconds=60, cycle_cost=3,
        ),
        _state(
            3, copies=copies, network=network, client=ceiling, phase="steady",
            label="Ingest holds, with drive speed to spare",
            description=L(
                novice=(
                    f"The server keeps storing at this rate. Its drives are "
                    f"writing {drive:.0f} gigabytes a second, {percent:.0f} "
                    f"percent of what they are rated for. At this pace an "
                    f"empty server would be full in about "
                    f"{hours_to_fill(copies, network):.1f} hours."
                ),
                standard=(
                    f"Sustained: the drives write {drive:.0f} GB/s, the client "
                    f"data and the peers' copies together, {percent:.0f}% of "
                    f"the 240 GB/s they are rated for. The node's "
                    f"{DRIVES * DRIVE_TB:.0f} TB raw would fill in "
                    f"{hours_to_fill(copies, network):.2f} hours."
                ),
                expert=(
                    f"Drives {drive:.0f}/240 GB/s ({percent:.0f}%). Fill "
                    f"{hours_to_fill(copies, network):.2f} h."
                ),
            ),
            active_regions=lit, failed_regions=[], elapsed_seconds=120, cycle_cost=2,
        ),
    ]
