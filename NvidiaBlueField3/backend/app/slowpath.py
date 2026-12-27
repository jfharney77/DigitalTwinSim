"""The slow path as a limit: how many new connections the free Arm cores can
accept, and what that does to the rate of one link (TI-065).

The trace shows one flow of a million packets: one packet goes to the Arm
cores and the rest stay in the hardware pipeline. That ratio belongs to the
traffic. This module varies it. Pure, like ``engine.py``: arithmetic only.

    pps               = line_rate / (8 x wire_bytes)
    new_flows_per_s   = pps / packets_per_flow
    arm_capacity      = free_cores / seconds_per_new_flow
    break_even        = pps / arm_capacity
    delivered         = min(line_rate, arm_capacity x packets_per_flow x bits)

The free cores are read from the engine's task ledger, so a change to
``_TASK_SPECS`` moves them. The core time per new flow is the twin's estimate:
no NVIDIA connection-setup rate for BlueField-3 was found (see
``VERIFICATION.md``), and one number stands for connection tracking, logging,
encryption setup and rule insertion together. So the output is a shape with a
break-even, not a benchmark.

One packet per new flow goes to the cores, as the trace draws it. NVIDIA says
only established connections can be offloaded
(https://docs.nvidia.com/doca/sdk/virtual-switch-on-bluefield.pdf), so a real
TCP handshake sends more.
"""

from __future__ import annotations

from . import engine
from .leveling import L
from .models import SlowPathFrame, SlowPathPoint, SlowPathResponse

#: The fastest port rate NVIDIA's datasheet lists for BlueField-3.
LINE_RATE_BPS = 400e9

#: Arm core time to set up one new flow. The twin's estimate, not published.
SECONDS_PER_NEW_FLOW = 20e-6

#: (id, label, bytes on the wire). The wire figure is the Ethernet frame plus
#: the 8-byte preamble and the 12-byte gap that every frame occupies.
FRAMES: tuple[tuple[str, str, int], ...] = (
    ("min", "64-byte frames (the smallest)", 84),
    ("mtu1500", "1,500-byte MTU (1,538 bytes on the wire)", 1_538),
    ("jumbo", "9,000-byte MTU (9,038 bytes on the wire)", 9_038),
)
DEFAULT_FRAME = "mtu1500"

#: Where the slider stops. 59 and 60 sit either side of the break-even at the
#: default frame size; the last is the trace's own flow.
PACKETS_PER_FLOW: tuple[int, ...] = (
    1, 2, 5, 10, 20, 50, 59, 60, 100, 200, 500, 1_000, 2_000, 5_000, 10_000,
    100_000, engine.FLOW_PACKETS,
)


def busy_cores() -> int:
    """Arm cores the trace's software tasks occupy on the card."""
    return engine.dpu_cores_busy(engine.tasks_under("zero-trust"))


def free_cores() -> int:
    return engine.DPU_ARM_CORES - busy_cores()


def packets_per_second(wire_bytes: int, line_rate_bps: float = LINE_RATE_BPS) -> float:
    return line_rate_bps / (8 * wire_bytes)


def new_flows_per_second(wire_bytes: int, packets_per_flow: float) -> float:
    """New flows the link brings each second when it runs at line rate."""
    if packets_per_flow < 1:
        raise ValueError("a flow has at least one packet")
    return packets_per_second(wire_bytes) / packets_per_flow


def arm_capacity() -> float:
    """New flows a second the free cores can set up."""
    return free_cores() / SECONDS_PER_NEW_FLOW


def break_even_packets(wire_bytes: int) -> float:
    """The flow length below which the free cores cannot keep the link full."""
    return packets_per_second(wire_bytes) / arm_capacity()


def cores_needed(wire_bytes: int, packets_per_flow: float) -> float:
    """Arm cores the first packets would occupy at line rate."""
    return new_flows_per_second(wire_bytes, packets_per_flow) * SECONDS_PER_NEW_FLOW


def delivered_bps(wire_bytes: int, packets_per_flow: float) -> float:
    if packets_per_flow < 1:
        raise ValueError("a flow has at least one packet")
    return min(LINE_RATE_BPS, arm_capacity() * packets_per_flow * wire_bytes * 8)


def slow_path_share(packets_per_flow: float) -> float:
    """Share of packets the Arm cores see: one per flow, as in the trace."""
    if packets_per_flow < 1:
        raise ValueError("a flow has at least one packet")
    return 1 / packets_per_flow


def point(wire_bytes: int, packets_per_flow: int) -> SlowPathPoint:
    delivered = delivered_bps(wire_bytes, packets_per_flow)
    return SlowPathPoint(
        packets_per_flow=packets_per_flow,
        new_flows_per_s=new_flows_per_second(wire_bytes, packets_per_flow),
        cores_needed=cores_needed(wire_bytes, packets_per_flow),
        delivered_gbps=delivered / 1e9,
        slow_path_share=slow_path_share(packets_per_flow),
        at_line_rate=delivered >= LINE_RATE_BPS,
    )


def response() -> SlowPathResponse:
    """Everything the panel draws: the slider only picks from this."""
    free = free_cores()
    busy = busy_cores()
    cap = arm_capacity()
    wire = dict((fid, w) for fid, _, w in FRAMES)[DEFAULT_FRAME]
    pps_m = packets_per_second(wire) / 1e6
    edge = break_even_packets(wire)
    long_flow = new_flows_per_second(wire, engine.FLOW_PACKETS)
    us = SECONDS_PER_NEW_FLOW * 1e6
    gbps = LINE_RATE_BPS / 1e9
    return SlowPathResponse(
        title="How long must a connection be?",
        explain=L(
            standard=(
                f"In the trace one flow sends a million packets and one of "
                f"them visits the Arm cores. That ratio comes from the "
                f"traffic, not from the card. A {gbps:.0f} Gb/s link of "
                f"1,538-byte frames carries {pps_m:.1f} million packets a "
                f"second, and every new flow costs the cores one decision. "
                f"The card's software tasks occupy {busy} of its "
                f"{engine.DPU_ARM_CORES} cores, which leaves {free}. At an "
                f"estimated {us:.0f} µs of core time per new flow those "
                f"{free} accept {cap:,.0f} new flows a second, so flows "
                f"shorter than about {edge:.0f} packets cannot run at line "
                f"rate. At a million packets a flow the same link needs only "
                f"{long_flow:.0f} new flows a second."
            ),
            novice=(
                f"The card has a fast part (packet hardware) and a slow part "
                f"(its own processor cores). The first packet of every new "
                f"connection goes to the slow part, which decides what to do "
                f"and then tells the hardware. After that the hardware handles "
                f"the rest of that connection on its own. In the trace one "
                f"connection sends a million packets, so the slow part is "
                f"hardly troubled. But some programs open a new connection "
                f"for every tiny request. The cores have {free} to spare out "
                f"of {engine.DPU_ARM_CORES}, and in this estimate each new "
                f"connection keeps one core busy for {us:.0f} millionths of a "
                f"second. That allows {cap:,.0f} new connections a second. To "
                f"keep a {gbps:.0f} gigabit link full with ordinary-sized "
                f"packets, each connection then has to carry at least about "
                f"{edge:.0f} packets. Move the slider and watch what happens "
                f"below that."
            ),
            expert=(
                f"{gbps:.0f} Gb/s at 1,538 B wire is {pps_m:.1f} Mpps. "
                f"{free} free cores at an estimated {us:.0f} µs per new flow "
                f"give {cap:,.0f} flows/s; break-even {edge:.0f} packets per "
                f"flow. At 10^6 packets per flow, {long_flow:.0f} flows/s."
            ),
        ),
        forbidden_note=L(
            standard=(
                "Forbidden flows take the same first-packet path, so a flood "
                "of new connections the policy will drop spends the same core "
                "time as a flood it will forward."
            ),
            novice=(
                "Connections the rules forbid also send their first packet to "
                "the slow part to be judged. So a flood of forbidden new "
                "connections keeps the cores just as busy as a flood of "
                "allowed ones."
            ),
            expert="Denied flows cost the same slow-path time as allowed ones.",
        ),
        limits=L(
            standard=(
                f"A shape with a break-even, not a benchmark. The {us:.0f} µs "
                f"is the twin's estimate; one number stands in for connection "
                f"tracking, logging, encryption setup and rule insertion, and "
                f"no NVIDIA connection-setup rate for BlueField-3 was found. "
                f"The model sends one packet per new flow to the cores; "
                f"NVIDIA says only established connections can be offloaded, "
                f"so a real TCP handshake sends more. The hardware's own "
                f"packet-rate limit for small frames is not modelled."
            ),
            novice=(
                f"Read this as the shape of a limit, not as a measured speed. "
                f"The {us:.0f} millionths of a second is this twin's own "
                f"guess, and no NVIDIA figure for it was found. A real "
                f"connection also sends more than one packet to the slow part, "
                f"because the hardware takes over only once the two ends have "
                f"greeted each other. The hardware has a top speed of its own "
                f"for very small packets, which is left out here."
            ),
            expert=(
                f"Estimate ({us:.0f} µs), no published BlueField-3 setup rate "
                f"found. One slow-path packet per flow (real TCP offloads "
                f"after the handshake). Pipeline Mpps limit not modelled."
            ),
        ),
        line_rate_gbps=gbps,
        dpu_arm_cores=engine.DPU_ARM_CORES,
        busy_cores=busy,
        free_cores=free,
        microseconds_per_new_flow=us,
        arm_flows_per_s=cap,
        default_frame_id=DEFAULT_FRAME,
        default_packets_per_flow=engine.FLOW_PACKETS,
        frames=[
            SlowPathFrame(
                id=fid,
                label=label,
                wire_bytes=w,
                packets_per_s=packets_per_second(w),
                break_even_packets=break_even_packets(w),
                points=[point(w, n) for n in PACKETS_PER_FLOW],
            )
            for fid, label, w in FRAMES
        ],
    )
