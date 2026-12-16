"""Storage bandwidth against network bandwidth, as arithmetic. Pure.

GB/s are decimal gigabytes (1e9 bytes) a second throughout.
"""

from __future__ import annotations

#: PCIe 5.0: 32 GT/s a lane with 128b/130b encoding (the standard's figures).
GEN5_GT_S = 32.0
GEN5_ENCODING = 128 / 130


def gen5_link_gbps(lanes: int) -> float:
    """What a Gen5 link of ``lanes`` lanes can carry one way, before packet
    overhead: 15.75 GB/s for x4, 63.0 for x16."""
    return lanes * GEN5_GT_S * GEN5_ENCODING / 8


def drive_side_gbps(drives: int, per_drive_gbps: float, lanes: int = 4) -> float:
    """What ``drives`` drives can deliver together: each the slower of the
    drive and its link."""
    return drives * min(per_drive_gbps, gen5_link_gbps(lanes))


def wire_gbps(gbe: float) -> float:
    """A network rate in gigabits a second, as gigabytes a second."""
    return gbe / 8


def drive_to_wire_ratio(drive_side: float, wire: float) -> float:
    return drive_side / wire


def per_drive_for_ratio(ratio: float, drives: int, wire: float) -> float:
    """The drive read rate at which the drive side is ``ratio`` times the wire."""
    return ratio * wire / drives


def degraded_read_extra_gbps(client_gbps: float, drives: int, data_shards: int) -> float:
    """Extra drive reads while one of ``drives`` is missing from erasure-coded
    data: one byte in ``drives`` must be rebuilt on the fly, at
    ``data_shards`` reads instead of one."""
    return client_gbps / drives * (data_shards - 1)


def local_rebuild_gbps(headroom_gbps: float, data_shards: int) -> float:
    """Data rebuilt a second when a local erasure-coded rebuild takes
    ``headroom_gbps`` of drive reads: each rebuilt byte costs ``data_shards``
    bytes read."""
    return headroom_gbps / data_shards


def rebuild_time_h(capacity_tb: float, rate_gbps: float) -> float:
    """Hours to put back ``capacity_tb`` terabytes at ``rate_gbps``."""
    return capacity_tb * 1000 / rate_gbps / 3600


# --- writes ------------------------------------------------------------------
# A balanced cluster: every node takes the same client writes, so what one
# node sends to its peers is what it receives from them. A network link is
# full duplex, so each direction has the whole of ``wire`` to itself.


def write_ceiling_gbps(wire: float, copies: int, shared_network: bool) -> float:
    """Client writes a node can take, a second, when every byte is kept
    ``copies`` times on different nodes. On one shared network each client byte
    arrives at a node ``copies`` times (once from the client, or forwarded by a
    peer). With a replica network of the same size, the client side carries
    each byte once and the replica side ``copies - 1`` times."""
    if copies < 1:
        raise ValueError("copies must be at least 1")
    if shared_network:
        return wire / copies
    return wire if copies <= 2 else wire / (copies - 1)


def ec_write_ceiling_gbps(wire: float, k: int, m: int, shared_network: bool,
                          client_splits: bool) -> float:
    """The same for a ``k``+``m`` erasure code spread across nodes, and here
    who splits the data matters. A client that sends each fragment to its own
    node puts ``(k+m)/k`` bytes into the nodes per byte of data, on the client
    network. A node that receives the whole write and then spreads the
    fragments takes the byte once from the client and ``(k+m-1)/k`` more from
    its peers."""
    if k < 1 or m < 0:
        raise ValueError("need k >= 1 and m >= 0")
    if client_splits:
        return wire * k / (k + m)
    between_nodes = (k + m - 1) / k
    if shared_network:
        return wire / (1 + between_nodes)
    return wire if between_nodes <= 1 else wire / between_nodes
