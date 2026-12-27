"""What the chassis wall costs an all-reduce (DCI-230). Pure arithmetic.

The bandwidth-only all-reduce (the alpha-beta model with alpha = 0): on a ring
of ``n`` members with per-direction link bandwidth ``B``, each member sends and
receives ``2(n-1)/n * S``, so ``t = 2(n-1)/n * S / B``. It is one textbook
schedule, not what a collective library would choose, and every figure it
gives is a lower bound: no per-step latency (unless asked for), no protocol
overhead, no congestion.

Bandwidths come from the twin's own constants (``engine.py``). NVLink's figure
is both directions added, so each way is half; a NIC's is bits one way.
"""

from __future__ import annotations

from .engine import (GPUS, NIC_GBITS, NVLINK_GBPS_BIDIR,
                     NVLINK_GBPS_BIDIR_B200)

GPUS_PER_SERVER = len(GPUS)
#: Both-direction NVLink figure per GPU, GB/s, by HGX board.
BOARD_NVLINK_GBPS = {
    "h100": NVLINK_GBPS_BIDIR,
    "h200": NVLINK_GBPS_BIDIR,
    "b200": NVLINK_GBPS_BIDIR_B200,
}


def nvlink_bytes_per_s(board: str = "h100") -> float:
    """One direction."""
    return BOARD_NVLINK_GBPS[board] / 2 * 1e9


def nic_bytes_per_s() -> float:
    """One direction: gigabits to bytes."""
    return NIC_GBITS / 8 * 1e9


def ring_allreduce_s(size: float, members: int, bandwidth: float,
                     alpha_s: float = 0.0) -> float:
    """``2(n-1)/n * S / B`` plus ``2(n-1)`` steps of latency."""
    if members <= 1:
        return 0.0
    return (2 * (members - 1) / members * size / bandwidth
            + 2 * (members - 1) * alpha_s)


def inside_phase_s(size: float, gpus: int, nvlink: float, alpha_s: float = 0.0) -> float:
    """A reduce-scatter (or an all-gather): half of a ring all-reduce."""
    return ring_allreduce_s(size, gpus, nvlink, alpha_s) / 2


def hierarchical_s(size: float, servers: int, gpus: int = GPUS_PER_SERVER,
                   nvlink: float | None = None, nic: float | None = None,
                   nics_per_server: int = GPUS_PER_SERVER,
                   alpha_s: float = 0.0) -> tuple[float, float, float]:
    """(reduce-scatter, cross-wall, all-gather) seconds. Each of the
    ``nics_per_server`` NICs all-reduces its own share of the payload with its
    counterparts. With fewer NICs than GPUs the extra hop over NVLink to the
    GPUs that own a NIC is not charged, which keeps the figure a lower bound."""
    nvlink = nvlink_bytes_per_s() if nvlink is None else nvlink
    nic = nic_bytes_per_s() if nic is None else nic
    inside = inside_phase_s(size, gpus, nvlink, alpha_s)
    cross = ring_allreduce_s(size / nics_per_server, servers, nic, alpha_s)
    return inside, cross, inside


def flat_ring_s(size: float, servers: int, gpus: int = GPUS_PER_SERVER,
                nic: float | None = None, alpha_s: float = 0.0) -> float:
    """One ring over every GPU whose wall crossings carry the whole stream at
    one NIC's speed, so the whole ring runs at that speed."""
    nic = nic_bytes_per_s() if nic is None else nic
    return ring_allreduce_s(size, servers * gpus, nic, alpha_s)


def _layout(id_: str, label: str, phases: tuple[float, float, float] | None,
            total: float, inside_total: float) -> dict:
    rs, cross, ag = phases if phases else (None, None, None)
    ms = lambda s: None if s is None else round(s * 1000, 2)  # noqa: E731
    return {
        "id": id_, "label": label,
        "reduceScatterMs": ms(rs), "crossWallMs": ms(cross), "allGatherMs": ms(ag),
        "totalMs": ms(total),
        "timesInside": round(total / inside_total, 1),
    }


def compare(size: int, servers: int, nics_per_server: int = GPUS_PER_SERVER,
            board: str = "h100", step_latency_us: float = 0.0) -> dict:
    """Every layout for one payload, as plain data."""
    nvlink, nic = nvlink_bytes_per_s(board), nic_bytes_per_s()
    alpha = step_latency_us * 1e-6
    inside = ring_allreduce_s(size, GPUS_PER_SERVER, nvlink, alpha)

    def phases(n: int) -> tuple[float, float, float]:
        return hierarchical_s(size, servers, nvlink=nvlink, nic=nic,
                              nics_per_server=n, alpha_s=alpha)

    chosen, one = phases(nics_per_server), phases(1)
    return {
        "bytes": size,
        "servers": servers,
        "nicsPerServer": nics_per_server,
        "board": board,
        "nvlinkGBpsEachWay": nvlink / 1e9,
        "nicGBpsEachWay": nic / 1e9,
        "stepLatencyUs": step_latency_us,
        "estimate": "bandwidth-only estimate, lower bound"
                    if step_latency_us == 0 else
                    "bandwidth plus a per-step latency you chose; still no "
                    "overhead or congestion",
        "layouts": [
            _layout("inside", "Inside one server (8 GPUs on NVLink)",
                    None, inside, inside),
            _layout("hierarchical",
                    f"Across the wall, {nics_per_server} NIC"
                    f"{'' if nics_per_server == 1 else 's'} per server",
                    chosen, sum(chosen), inside),
            _layout("shared-nic", "Across the wall, one NIC per server",
                    one, sum(one), inside),
            _layout("flat-ring", "One flat ring at one NIC's speed", None,
                    flat_ring_s(size, servers, nic=nic, alpha_s=alpha), inside),
        ],
    }
