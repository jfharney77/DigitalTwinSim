"""How far away the desktop can be (DCI-289). Pure arithmetic, no IO.

The session trace says a key press takes 28 ms to become a changed pixel and
marks the figure illustrative. This module splits a round trip into work that
does not depend on distance and time spent in the fibre, so the network part
can be read as kilometres::

    rtt     = fixed + 2 * route_factor * distance_km * FIBRE_MS_PER_KM
    fixed   = input + host render + capture and encode + decode + frame wait
    reach   = (budget - fixed - jitter) / (2 * FIBRE_MS_PER_KM * route_factor)

Every term is an estimate, and the page lets each one move. Two things are
not estimates: the speed of light in glass (about 200 km per millisecond,
from a refractive index near 1.47), and the vendors' frame-rate defaults read
on 2026-12-19, which are in ``VENDOR_FRAME_RATES`` with their pages.

The frame wait is half a frame period at the host's frame rate: on average a
change waits that long for the next frame to be captured. At 60 frames a
second that is 8.33 ms, not the 8 ms a rounder table would use, so the fixed
work is 20.33 ms and the trace's 28 ms leaves 7.67 ms for the network.
"""

from __future__ import annotations

from typing import NamedTuple

#: One kilometre of fibre, one way. Light in glass covers about 200 km/ms.
FIBRE_MS_PER_KM = 0.005

#: Fibre does not follow the great circle. A guess; the page lets it move.
ROUTE_FACTOR = 1.5

#: Extra allowed for the slow packets (p99) when a budget is a promise.
JITTER_MS = 5.0

#: The frame rate the trace's 28 ms is split at. Citrix and RDP both ship
#: capped at 30 (VENDOR_FRAME_RATES), so this is a tuned host, not a default.
DEFAULT_FPS = 60
FRAME_RATES = (60, 30)

#: The trace's figure (engine.py work steps), "key press to changed pixel".
TRACE_BUDGET_MS = 28.0


class Part(NamedTuple):
    id: str
    label: str
    ms: float
    why: str


#: The work that costs the same at any distance, frame wait excluded.
PARTS: tuple[Part, ...] = (
    Part("input", "Input sampling", 1.0, "a USB keyboard polled about every millisecond"),
    Part("render", "Host application and render", 3.0, "an editor redrawing one line"),
    Part("encode", "Capture and encode", 5.0, "the remote-display codec on the host"),
    Part("decode", "Decode", 3.0, "the thin client's hardware decoder"),
)


class Budget(NamedTuple):
    id: str
    ms: float
    jitter_ms: float
    label: str
    basis: str
    url: str | None


#: The budgets the page draws. 50 ms is a rule of thumb with no source read;
#: 0.1 s is Nielsen's limit for a response that feels instantaneous, a
#: usability heuristic and not a hard line.
BUDGETS: tuple[Budget, ...] = (
    Budget("trace", TRACE_BUDGET_MS, 0.0, "28 ms, the recorded session",
           "the trace's own figure, illustrative; an average, so no jitter allowance", None),
    Budget("typing", 50.0, JITTER_MS, "50 ms, a typing budget",
           "a rule of thumb, no source read", None),
    Budget("instant", 100.0, JITTER_MS, "100 ms, Nielsen's 0.1 second",
           "a usability heuristic: about the limit for a response to feel instantaneous",
           "https://www.nngroup.com/articles/response-times-3-important-limits/"),
)

#: Microsoft's guidance is on the network alone, not key press to pixel:
#: round-trip time from the client's network to the Azure region under 150 ms.
MICROSOFT_NETWORK_RTT_MS = 150.0
MICROSOFT_RTT_URL = "https://learn.microsoft.com/en-us/azure/virtual-desktop/prerequisites"


class VendorFrameRate(NamedTuple):
    vendor: str
    fps: int | None
    says: str
    url: str | None


VENDOR_FRAME_RATES: tuple[VendorFrameRate, ...] = (
    VendorFrameRate(
        "Citrix HDX", 30,
        "Target frame rate: by default, the maximum is 30 frames per second",
        "https://docs.citrix.com/en-us/citrix-virtual-apps-desktops/policies/reference/ica-policy-settings/visual-display-policy-settings.html",
    ),
    VendorFrameRate(
        "Microsoft RDP", 30,
        "Limited to 30 frames per second unless a registry value on the session host raises it to 60",
        "https://learn.microsoft.com/en-us/troubleshoot/windows-server/remote/frame-rate-limited-to-30-fps",
    ),
    VendorFrameRate("Omnissa Blast", None, "Not read: the policy page did not give its text to a plain fetch", None),
)


def frame_wait_ms(fps: float) -> float:
    """Half a frame period: the average wait for the next captured frame."""
    if fps <= 0:
        raise ValueError("frame rate must be positive")
    return 500.0 / fps


def fixed_ms(parts=PARTS, fps: float = DEFAULT_FPS, wait_ms: float | None = None) -> float:
    """The distance-free work. ``parts`` is Parts or bare milliseconds;
    ``wait_ms`` overrides the half-frame wait (the spec's table rounds it)."""
    wait = frame_wait_ms(fps) if wait_ms is None else wait_ms
    return sum(p.ms if isinstance(p, Part) else float(p) for p in parts) + wait


def network_ms(distance_km: float, route_factor: float = ROUTE_FACTOR) -> float:
    """Round trip in the fibre for a map distance."""
    return 2.0 * route_factor * distance_km * FIBRE_MS_PER_KM


def rtt_ms(
    distance_km: float,
    fixed: float | None = None,
    jitter_ms: float = 0.0,
    route_factor: float = ROUTE_FACTOR,
) -> float:
    """Key press to changed pixel for a desktop ``distance_km`` away on the map."""
    base = fixed_ms() if fixed is None else fixed
    return base + jitter_ms + network_ms(distance_km, route_factor)


def reach_km(
    budget_ms: float,
    fixed: float | None = None,
    jitter_ms: float = 0.0,
    route_factor: float = ROUTE_FACTOR,
) -> float:
    """Map distance a budget reaches. Zero when the fixed work already spends it."""
    base = fixed_ms() if fixed is None else fixed
    left = budget_ms - base - jitter_ms
    return max(0.0, left) / (2.0 * FIBRE_MS_PER_KM * route_factor)


def frame_rate_cost_km(slow_fps: float = 30, fast_fps: float = 60, route_factor: float = ROUTE_FACTOR) -> float:
    """Reach lost by running the host at the slower frame rate, at any budget
    both can meet."""
    return (frame_wait_ms(slow_fps) - frame_wait_ms(fast_fps)) / (2.0 * FIBRE_MS_PER_KM * route_factor)


#: The distance at which the split gives the trace's own 28 ms: about 511 km.
DEFAULT_DISTANCE_KM = reach_km(TRACE_BUDGET_MS)

#: What the engine's work steps carry. Rounded so float noise in the round
#: trip above can never reach the wire; tests pin it to 28.0 exactly.
TRACE_RTT_MS = round(rtt_ms(DEFAULT_DISTANCE_KM), 6)
