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
