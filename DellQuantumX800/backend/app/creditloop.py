"""How much of a receive buffer one busy link needs, from its length (DCI-250).

A sender may transmit only against credits the receiver has returned, so a
link stays busy only while the credits outstanding cover everything sent in
one credit loop: the cable there, the cable back and the processing at both
ends. That is the link's bandwidth-delay product, and it grows with length.

Pure closed form. The buffer and the processing time are ESTIMATES: no
published per-port buffer size for the Q3400 was found. The model is per link; it
leaves out virtual lanes, the 64-byte credit unit and the packet size, which
move a result by a packet or two. Sizes are KiB (1,024 bytes).
"""

from __future__ import annotations

from .leveling import L
from .models import CreditLoopConstant, CreditLoopResponse, CreditLoopRow

RATE_GBPS = 800  # sourced: the port speed in the anatomy's stats
NS_PER_M = 4.9  # physics: light in glass fibre; close enough for copper
T_PROC_NS = 200  # estimate: serialisation, FEC and pipeline, both ends
KIB = 1024
# Estimate, chosen so a 30 m link at full load holds about half its buffer,
# the share this twin used before the length was modelled.
BUFFER_BYTES = 96 * KIB

# The slider's stops, metres.
LENGTHS_M = (
    1, 2, 3, 5, 7, 10, 15, 20, 30, 40, 50, 60, 70, 80, 100, 150, 200, 300,
    500, 700, 1000, 1500, 2000,
)


def rtt_ns(
    length_m: float, t_proc_ns: float = T_PROC_NS, ns_per_m: float = NS_PER_M
) -> float:
    """One credit loop: down the cable, back up it, and the processing."""
    return 2 * length_m * ns_per_m + t_proc_ns


def bdp_bytes(rate_gbps: float, rtt: float) -> float:
    """Bytes sent in one credit loop. 1 Gb/s is 1/8 byte per nanosecond."""
    return rate_gbps / 8 * rtt


def held_share(load: float, bdp: float, buffer: float) -> float:
    """Share of the buffer's credits out on loan at ``load`` (0 to 1). Above 1
    the link would need more credits than the receiver has."""
    return load * bdp / buffer


def ceiling(bdp: float, buffer: float) -> float:
    """The most of its line rate a link can carry on this buffer."""
    return min(1.0, buffer / bdp)


def free_share(load_percent: float, length_m: float) -> float:
    """Credits still free at the receiver, 0 to 1, for the map's meters."""
    bdp = bdp_bytes(RATE_GBPS, rtt_ns(length_m))
    return round(max(0.0, 1 - held_share(load_percent / 100, bdp, BUFFER_BYTES)), 2)


def row(length_m: float) -> CreditLoopRow:
    rtt = rtt_ns(length_m)
    bdp = bdp_bytes(RATE_GBPS, rtt)
    return CreditLoopRow(
        length_m=length_m,
        round_trip_ns=round(rtt, 1),
        processing_percent=round(100 * T_PROC_NS / rtt, 1),
        in_flight_kib=round(bdp / KIB, 1),
        held_share=round(held_share(1, bdp, BUFFER_BYTES), 3),
        ceiling_percent=round(100 * ceiling(bdp, BUFFER_BYTES), 1),
    )


def credit_loop() -> CreditLoopResponse:
    return CreditLoopResponse(
        constants=[
            CreditLoopConstant(
                label="Link rate", value=RATE_GBPS, unit="Gb/s", basis="sourced"),
            CreditLoopConstant(
                label="Delay in the cable", value=NS_PER_M, unit="ns/m", basis="physics"),
            CreditLoopConstant(
                label="Processing, both ends", value=T_PROC_NS, unit="ns", basis="estimate"),
            CreditLoopConstant(
                label="Receive buffer", value=BUFFER_BYTES // KIB, unit="KiB", basis="estimate"),
        ],
        rows=[row(m) for m in LENGTHS_M],
        note=L(
            novice=(
                "A credit is the receiver's promise of room. The sender gets a "
                "credit back only after its data has crossed the cable, been "
                "dealt with, and the answer has crossed the cable again. On a "
                "longer cable that takes longer, so more of the receiver's room "
                "is promised at any moment. Once all of it is promised, the "
                "sender has to pause, even though the cable itself could carry "
                "more. Nothing is lost; the link is just slower. Very long links "
                "use special boxes with much more room in them."
            ),
            standard=(
                "A longer cable keeps each credit away for longer, so a busy link "
                "needs more of the receiver's buffer. When it needs more than the "
                "buffer holds, the sender runs out of credit before the link runs "
                "out of bandwidth. Nothing is lost; the link carries less. "
                "Long-reach InfiniBand uses range extenders with deep buffers for "
                "this reason."
            ),
            expert=(
                "Credits outstanding = rate × round trip. Past buffer = BDP, "
                "throughput caps at buffer / BDP, still lossless. Long-haul IB "
                "needs deep-buffered extenders."
            ),
        ),
    )
