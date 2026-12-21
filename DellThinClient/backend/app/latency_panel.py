"""The ``/api/latency`` answer (DCI-289): the parts of a key press, the reach
of each budget at both frame rates, and the prose. The page's sliders redo the
same three lines of arithmetic in ``frontend/src/latency.ts``, which is tested
against this answer."""

from __future__ import annotations

from . import latency as M
from .leveling import L
from .models import (
    LatencyBudget,
    LatencyPart,
    LatencyResponse,
    LatencyWorked,
    ReachRow,
    VendorFrameRate,
)

#: The question the spec set as a lab: users 1,200 km from the region.
WORKED_DISTANCE_KM = 1200.0

FINDING = L(
    standard=(
        "Most of a key press's delay is work that happens at any distance: reading the key, "
        "drawing, encoding, decoding and waiting for the next frame. The fibre adds about 1 ms of "
        "round trip for every 100 km of cable, and cable runs longer than the map distance. So "
        "moving the desktop closer buys less than people expect, and the host's frame rate is "
        "worth hundreds of kilometres."
    ),
    novice=(
        "When you press a key, the letter has to travel to the building where your desktop runs "
        "and the new picture has to travel back. Light in a glass cable is fast: 100 km of cable "
        "adds about a thousandth of a second to the round trip. Most of the wait is not the "
        "journey. It is the work at each end, and the wait for the next picture to be sent, "
        "which costs the same however near the building is."
    ),
    plain=(
        "A key press waits for two things. One is work at each end: reading the key, drawing the "
        "change, packing the picture, unpacking it, and waiting for the next picture to go out. "
        "The other is the trip through the cable, about 1 ms for every 100 km there and back. "
        "The first part is the bigger one here, so a nearer datacentre helps less than you might "
        "think."
    ),
    technical=(
        "RTT = fixed + jitter + 2 x route factor x distance x 5 us/km. Fixed is input, render, "
        "encode, decode and half a host frame period. At 60 fps fixed is 20.33 ms of the trace's "
        "28 ms, leaving 7.67 ms of fibre: about 767 km of cable, about 511 km on the map at a "
        "route factor of 1.5."
    ),
    expert="Fixed 20.33 ms at 60 fps; 1 ms RTT per 100 km of fibre; reach = (budget - fixed - jitter) / (10 us/km x k).",
)

DEFAULTS_NOTE = L(
    standard=(
        "Citrix's default frame-rate ceiling is 30 frames a second, and RDP is limited to 30 "
        "unless a registry value on the session host raises it. The session's 28 ms assumes a "
        "host set to 60. At 30 the fixed work alone is 28.67 ms, so on these estimates an "
        "untuned host cannot give 28 ms at any distance."
    ),
    novice=(
        "Out of the box, Citrix and Microsoft's remote desktop send at most 30 pictures a "
        "second. The 28 ms in the recording above needs 60 pictures a second, which somebody has "
        "to switch on. At 30, the waiting and the work come to a little more than 28 ms before "
        "the signal has travelled anywhere."
    ),
    plain=(
        "Citrix and Microsoft's remote desktop are set to 30 frames a second unless someone "
        "changes it. The recording's 28 ms assumes 60. At 30 the work at each end already takes "
        "28.67 ms, so 28 ms cannot be reached however close the desktop is."
    ),
    technical=(
        "Vendor defaults read today: HDX target frame rate 30 fps maximum; RDP 30 fps unless "
        "DWMFRAMEINTERVAL is set on the session host. The trace's 28 ms is split at 60 fps. At "
        "30 fps fixed = 28.67 ms, more than 28, so the reach is zero."
    ),
    expert="HDX and RDP default to 30 fps. Trace split assumes 60; at 30, fixed (28.67 ms) exceeds 28 ms.",
)

CAVEAT = L(
    standard=(
        "Every part of the budget is an estimate, and so is the route factor. The distances are "
        "what the arithmetic gives for fibre at that factor. They are not measurements of any "
        "route and not a recommendation of a region. One frame-wait term stands in for how each "
        "protocol paces its frames."
    ),
    novice=(
        "Nobody measured these. Each number in the bar is our own reasonable guess, and real "
        "cables wander more or less than we assumed. Use the sliders to try your own figures, "
        "and do not read the distances as advice about where to put a desktop."
    ),
    plain=(
        "These are guesses, each one adjustable below. Real cable routes differ from place to "
        "place. The distances show how the sum works. They do not tell you which datacentre "
        "to choose."
    ),
    technical=(
        "All parts and the route factor (1.5) are estimates; 5 us/km follows from a fibre index "
        "near 1.47. Distances are great-circle equivalents at that factor, not route "
        "measurements. Frame pacing is reduced to half a host frame period."
    ),
    expert="All terms estimated except c/n. Great-circle equivalents at k = 1.5, not routes. Not a region recommendation.",
)

ANSWER = L(
    standard=(
        "Raising the host from 30 to 60 frames a second saves 8.33 ms, the same as moving the "
        "desktop about 556 km closer. At 1,200 km that is 46.7 ms down to 38.3 ms, and it is a "
        "setting, not a new site."
    ),
    novice=(
        "Sending 60 pictures a second in place of 30 halves the wait for the next picture. That "
        "saves as much time as moving the desktop about 556 km nearer, and it is a setting "
        "somebody can change in an afternoon."
    ),
    expert="30 to 60 fps: -8.33 ms, equivalent to 556 km of map distance at k = 1.5.",
)


def _round(x: float) -> float:
    return round(x, 3)


def build() -> LatencyResponse:
    reach = []
    for b in M.BUDGETS:
        for fps in M.FRAME_RATES:
            fixed = M.fixed_ms(fps=fps)
            km = M.reach_km(b.ms, fixed, b.jitter_ms)
            reach.append(
                ReachRow(
                    budget=b.id, fps=fps, fixed_ms=_round(fixed),
                    network_ms=_round(max(0.0, b.ms - fixed - b.jitter_ms)),
                    fibre_km=_round(km * M.ROUTE_FACTOR), reach_km=_round(km),
                )
            )
    slow, fast = 30, 60
    rtt_slow = M.rtt_ms(WORKED_DISTANCE_KM, M.fixed_ms(fps=slow))
    rtt_fast = M.rtt_ms(WORKED_DISTANCE_KM, M.fixed_ms(fps=fast))
    return LatencyResponse(
        parts=[LatencyPart(id=p.id, label=p.label, ms=p.ms, why=p.why) for p in M.PARTS],
        frame_rates=list(M.FRAME_RATES),
        default_fps=M.DEFAULT_FPS,
        fibre_ms_per_km=M.FIBRE_MS_PER_KM,
        route_factor=M.ROUTE_FACTOR,
        jitter_ms=M.JITTER_MS,
        trace_rtt_ms=M.TRACE_RTT_MS,
        default_distance_km=_round(M.DEFAULT_DISTANCE_KM),
        budgets=[
            LatencyBudget(id=b.id, ms=b.ms, jitter_ms=b.jitter_ms, label=b.label, basis=b.basis, url=b.url)
            for b in M.BUDGETS
        ],
        reach=reach,
        frame_rate_cost_km=_round(M.frame_rate_cost_km()),
        vendor_frame_rates=[
            VendorFrameRate(vendor=v.vendor, fps=v.fps, says=v.says, url=v.url) for v in M.VENDOR_FRAME_RATES
        ],
        microsoft_network_rtt_ms=M.MICROSOFT_NETWORK_RTT_MS,
        microsoft_reach_km=_round(M.reach_km(M.MICROSOFT_NETWORK_RTT_MS, 0.0)),
        microsoft_url=M.MICROSOFT_RTT_URL,
        worked=LatencyWorked(
            distance_km=WORKED_DISTANCE_KM, slow_fps=slow, fast_fps=fast,
            rtt_slow_ms=_round(rtt_slow), rtt_fast_ms=_round(rtt_fast),
            saved_ms=_round(rtt_slow - rtt_fast), same_as_km=_round(M.frame_rate_cost_km(slow, fast)),
            answer=ANSWER,
        ),
        finding=FINDING,
        defaults_note=DEFAULTS_NOTE,
        caveat=CAVEAT,
    )


LATENCY = build()
