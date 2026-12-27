"""One dead SuperNIC: run on seven ports, restart on a spare node, or stop
for a tray swap (DCI-344).

Pure arithmetic over reader settings, the same purity rule as ``engine.py``.
Nothing here is a measured fact and nothing is Dell's or NVIDIA's figure:
the communication share, the overlap, and every repair and restart time are
inputs.

The model. A synchronous training step takes compute ``c`` and cross-server
communication ``m`` per GPU, and ``phi = m / (c + m)`` is the communication
share. With one port dead the busiest live port carries ``k`` healthy shares
(``engine.cross_time_factor(7, split)``: 2 with the old shares handed whole
to one neighbour, 8/7 re-cut evenly), so the cross-server part takes ``k``
times as long (a bandwidth bound, as in the port-down scenario)::

    no overlap:    step = c + k m           against  c + m
    full overlap:  step = max(c, k m)       against  max(c, m)
    slowdown s = degraded step / healthy step
    loss rate  l = 1 - 1/s                  job-hours lost per hour of running

Choices, in job-hours lost, with ``W`` hours to the next maintenance window:

    run degraded until the window   a + W l
    restart on a spare node now     r
    stop now for a tray swap        R + r

``a`` is what rebuilding the communicator costs. NVIDIA's NCCL guide calls a
network failure fatal for a communicator, which the application aborts and
creates again; a framework that can only do that by restarting from its
checkpoint pays ``a = r``, and then a spare node always beats running
degraded.
"""

from __future__ import annotations

from .engine import GPUS, cross_time_factor, detour_path, neighbour_for
from .models import NodeAnatomy

#: The panel's defaults. All are reader settings (estimates), none sourced.
DEFAULT_PHI = 0.25
DEFAULT_WINDOW_H = 12.0
DEFAULT_RESTART_H = 0.5
DEFAULT_TRAY_H = 4.0
DEFAULT_ABORT_H = 0.0
#: The catalog item's worked table: communication shares, no overlap.
WORKED_PHIS = (0.10, 0.20, 0.25, 0.30)


def _r(x: float | None) -> float | None:
    """Served figures are rounded so the answer does not carry float dust."""
    return None if x is None else round(x, 9)


def busiest_port_shares(split: str) -> float:
    """Healthy shares on the busiest of the seven live ports."""
    return cross_time_factor(len(GPUS) - 1, split)


def degraded_slowdown(phi: float, overlap: bool, shares: float = 2.0) -> float:
    """Degraded step time over healthy step time."""
    if not 0.0 <= phi < 1.0:
        raise ValueError(f"phi must be in [0, 1), not {phi}")
    if shares < 1.0:
        raise ValueError(f"shares must be at least 1, not {shares}")
    c, m = 1.0 - phi, phi
    if overlap:
        return max(c, shares * m) / max(c, m)
    return (c + shares * m) / (c + m)


def loss_rate(slowdown: float) -> float:
    """Job-hours lost per hour of running at this slowdown."""
    return 1.0 - 1.0 / slowdown


def no_loss_ceiling(shares: float) -> float:
    """With full overlap, the largest communication share that still costs
    nothing on seven ports: ``k m <= c``, so ``phi <= 1 / (1 + k)``."""
    return 1.0 / (1.0 + shares)


def break_even_h(alternative_h: float, abort_h: float, rate: float) -> float | None:
    """The window length at which running degraded costs what the
    alternative costs. ``None``: degraded never costs that much (no loss).
    ``0.0``: degraded already costs more before the first hour."""
    if alternative_h <= abort_h:
        return 0.0
    if rate <= 0.0:
        return None
    return (alternative_h - abort_h) / rate


def choices(
    phi: float,
    overlap: bool,
    window_h: float,
    restart_h: float,
    tray_h: float,
    spare: bool,
    abort_h: float = DEFAULT_ABORT_H,
    split: str = "fixed",
) -> dict:
    """The three choices' costs in job-hours, the cheapest one a site
    has, and both break-even windows."""
    shares = busiest_port_shares(split)
    s = degraded_slowdown(phi, overlap, shares)
    rate = loss_rate(s)
    rows = [
        dict(id="degrade", cost_h=_r(abort_h + window_h * rate), available=True),
        dict(id="spare", cost_h=_r(restart_h), available=spare),
        dict(id="tray", cost_h=_r(tray_h + restart_h), available=True),
    ]
    best = min((r for r in rows if r["available"]), key=lambda r: r["cost_h"])
    return dict(
        phi=phi,
        overlap=overlap,
        split=split,
        shares_on_busiest_port=_r(shares),
        slowdown=_r(s),
        loss_rate=_r(rate),
        no_loss_ceiling=_r(no_loss_ceiling(shares)) if overlap else None,
        choices=rows,
        best=best["id"],
        break_even_spare_h=_r(break_even_h(restart_h, abort_h, rate)),
        break_even_tray_h=_r(break_even_h(tray_h + restart_h, abort_h, rate)),
    )


def worked_rows(
    restart_h: float = DEFAULT_RESTART_H, tray_h: float = DEFAULT_TRAY_H
) -> list[dict]:
    """The item's table: no overlap, fixed split, nothing lost to the abort."""
    rows = []
    for phi in WORKED_PHIS:
        rate = loss_rate(degraded_slowdown(phi, False))
        rows.append(
            dict(
                phi=phi,
                loss_rate=_r(rate),
                break_even_spare_h=_r(break_even_h(restart_h, 0.0, rate)),
                break_even_tray_h=_r(break_even_h(tray_h + restart_h, 0.0, rate)),
            )
        )
    return rows


def rerouted_paths(anatomy: NodeAnatomy, dead_gpu: str) -> dict:
    """Whose port carries two shares when ``dead_gpu`` (``g1`` to ``g8``)
    loses its own, under the fixed split, and the road there: over NVLink to
    the neighbour, then out along the neighbour's own path. The neighbour
    rule is ``engine.neighbour_for``: the nearest GPU after the dead one."""
    if dead_gpu not in GPUS:
        raise ValueError(f"unknown GPU {dead_gpu!r}")
    live = {g: 1.0 for g in GPUS if g != dead_gpu}
    taker = neighbour_for(dead_gpu, live)
    path = detour_path(anatomy, f"gpu-{dead_gpu}", f"gpu-{taker}")
    return dict(dead_gpu=dead_gpu, neighbour=taker, path=path, port=path[-1])


#: What the panel says about its own model. Plain strings, one register.
NOTES = [
    "Every input is a setting to change: the communication share, the "
    "overlap, the window and both repair times are estimates, not Dell's or "
    "NVIDIA's figures.",
    "The slowdown is a bandwidth bound: the busiest port carries two shares "
    "(or 8/7 if the payload is re-cut evenly) and sets the step. It ignores "
    "latency and the NVLink hop.",
    "NVIDIA's NCCL guide says a network failure is fatal for a communicator, "
    "which the application aborts and creates again, and that NCCL can send "
    "through another GPU's NIC over NVLink. If your framework can only "
    "rebuild by restarting from a checkpoint, set the rebuild time to the "
    "restart time: a spare node then always beats running degraded.",
    "Dell's service manual was not readable (HTTP 403), so the tray swap "
    "time is an estimate and no slot-NIC figure for the XE9680 is shown "
    "beside it.",
]
