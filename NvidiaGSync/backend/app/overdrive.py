"""Overdrive against the hold time (TI-028): where a slowly moving pixel is
when the next scan starts.

The panel is taken to be a liquid-crystal one and each pixel a first-order
system: driven at ``V`` from ``L0`` it sits at
``L(t) = V + (L0 - V) e^(-t / tau)``. Overdrive picks ``V`` so that ``L``
equals the target after one *expected* hold. The real hold is the gap between
this scan start and the next one, taken from ``engine.present_variable`` over
the trace's own frames (repeat scans included), so this module has no
presentation rule of its own.

Three policies:

* ``off``       drive the target itself.
* ``fixed``     drive for one scan at the ceiling rate (2.78 ms at 360 Hz).
* ``variable``  drive for the previous scan-to-scan gap, since the next one is
  not known yet.

The error here is a pixel ending past or short of its value. It is not a tear,
and it touches no counter of the engine's.

What is assumed: the first-order pixel, ``tau`` (an **estimate**; real
grey-to-grey times vary by transition), the two transitions, and each frame
being one step taken from rest, with no error carried into the next. Same
purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

import math
from bisect import bisect_right

from .engine import MAX_REFRESH_HZ, SCAN_TICKS, TICKS_PER_MS, present_variable
from .leveling import L
from .models import (
    OverdriveFrame,
    OverdriveModel,
    OverdrivePolicyRun,
    SourceLink,
)

POLICIES = ("off", "fixed", "variable")

POLICY_LABELS = {
    "off": "No overdrive",
    "fixed": f"Fixed, tuned for {MAX_REFRESH_HZ} Hz",
    "variable": "Variable, from the previous hold",
}

#: Estimate: the pixel's time constant, milliseconds.
TAU_MS = 3.0
TAU_MS_MIN = 0.5
TAU_MS_MAX = 10.0

#: (start, target) as a fraction of the panel's range.
TRANSITIONS = {
    "mid": (0.25, 0.5),   # a mid grey with room above it to overdrive into
    "full": (0.0, 1.0),   # black to white: nothing above white to drive with
}

SOURCES = [
    SourceLink(
        label=(
            "Tom's Hardware, Nvidia's G-Sync updates (31 May 2015): NVIDIA's "
            "variable overdrive predicts the next frame time, based to a "
            "great extent on the previous one"
        ),
        url="https://www.tomshardware.com/news/nvidia-g-sync-windowed-mode,29198.html",
    ),
    SourceLink(
        label=(
            "PC Perspective, G-Sync for notebooks (31 May 2015): the module "
            "is tuned to the panel for ghosting and variable overdrive"
        ),
        url="https://pcper.com/2015/05/nvidia-g-sync-for-notebooks-announced-no-module-required/",
    ),
    SourceLink(
        label="NVIDIA, G-SYNC monitors: variable overdrive is listed for the G-SYNC tier",
        url="https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/",
    ),
]


def level_at(start: float, drive: float, t_ms: float, tau_ms: float) -> float:
    """The pixel ``t_ms`` after being driven at ``drive`` from ``start``."""
    return drive + (start - drive) * math.exp(-t_ms / tau_ms)


def wanted_drive(start: float, target: float, hold_ms: float, tau_ms: float) -> float:
    """The drive that would land on ``target`` after ``hold_ms``, whether or
    not the panel can produce it."""
    left = math.exp(-hold_ms / tau_ms)
    return (target - start * left) / (1 - left)


def drive_for(start: float, target: float, hold_ms: float, tau_ms: float) -> float:
    """``wanted_drive`` clipped to the panel's range (0 to 1)."""
    return min(1.0, max(0.0, wanted_drive(start, target, hold_ms, tau_ms)))


def error_percent(start: float, target: float, drive: float,
                  hold_ms: float, tau_ms: float) -> float:
    """Signed error at the next scan, as a percentage of the step: positive
    went past the target, negative fell short."""
    level = level_at(start, drive, hold_ms, tau_ms)
    return (level - target) / (target - start) * 100


def scan_gaps(frames: list[int]) -> list[tuple[int, int | None]]:
    """For each frame on the variable-refresh path: ``(gap before its scan,
    gap after it)`` in ticks, scan start to scan start. The second is None for
    the run's last frame, which no scan follows."""
    records, scans = present_variable(frames)
    out: list[tuple[int, int | None]] = []
    for r in records:
        i = bisect_right(scans, r["flip"]) - 1      # this frame's own scan
        after = scans[i + 1] - scans[i] if i + 1 < len(scans) else None
        out.append((scans[i] - scans[i - 1], after))
    return out


def policy_run(policy: str, frames: list[int], tau_ms: float = TAU_MS,
               transition: str = "mid") -> OverdrivePolicyRun:
    start, target = TRANSITIONS[transition]
    rows: list[OverdriveFrame] = []
    for index, (before, after) in enumerate(scan_gaps(frames)):
        if after is None:
            continue
        hold = after / TICKS_PER_MS
        expected = {
            "off": None,
            "fixed": SCAN_TICKS / TICKS_PER_MS,
            "variable": before / TICKS_PER_MS,
        }[policy]
        wanted = (target if expected is None
                  else wanted_drive(start, target, expected, tau_ms))
        drive = min(1.0, max(0.0, wanted))
        rows.append(OverdriveFrame(
            index=index,
            hold_ms=round(hold, 3),
            expected_hold_ms=None if expected is None else round(expected, 3),
            drive=round(drive, 6),
            clipped=abs(wanted - drive) > 1e-9,
            error_percent=round(error_percent(start, target, drive, hold, tau_ms), 2) + 0.0,
        ))
    worst = max(rows, key=lambda r: abs(r.error_percent), default=None)
    return OverdrivePolicyRun(
        policy=policy,
        label=POLICY_LABELS[policy],
        worst_percent=worst.error_percent if worst else 0.0,
        worst_frame=worst.index if worst else None,
        frames=rows,
    )


def overdrive_model(frames: list[int], tau_ms: float = TAU_MS,
                    transition: str = "mid",
                    policy: str | None = None) -> OverdriveModel:
    """What the strip draws: one run per policy (or the one asked for)."""
    start, target = TRANSITIONS[transition]
    # The worked figures in the prose, computed so they cannot drift.
    tuned = SCAN_TICKS / TICKS_PER_MS
    a, b = TRANSITIONS["mid"]
    pushed = drive_for(a, b, tuned, TAU_MS)
    at_48 = error_percent(a, b, pushed, 1000 / 48, TAU_MS)
    return OverdriveModel(
        tau_ms=tau_ms,
        transition=transition,
        start_level=start,
        target_level=target,
        tuned_hold_ms=round(tuned, 3),
        policies=[
            policy_run(p, frames, tau_ms, transition)
            for p in POLICIES if policy in (None, p)
        ],
        title="Overdrive against the hold time",
        note=L(
            novice=(
                "A liquid-crystal pixel changes shade slowly. So the screen "
                "pushes it past the shade it wants, and counts on the next "
                "picture arriving just as the pixel gets there. That push is "
                "called overdrive. With variable refresh the next picture can "
                "come much later than expected, and the pixel keeps going, "
                f"past the shade. A push that is exactly right for {tuned:.2f} "
                f"ms overshoots by about {at_48:.0f}% of the change when the "
                "picture stays for 20.8 ms. Choosing the push from how long "
                "the last picture stayed removes the error whenever the "
                "timing holds steady. This is not tearing: it is one pixel "
                "ending at the wrong shade."
            ),
            standard=(
                "A liquid-crystal pixel is driven past its target so that it "
                "arrives within one hold. Tuned for one scan at "
                f"{MAX_REFRESH_HZ} Hz ({tuned:.2f} ms) and held 20.8 ms (48 "
                f"Hz), a mid-grey step overshoots by {at_48:.0f}% with a "
                f"{TAU_MS:g} ms time constant (estimate). Variable overdrive "
                "drives for the previous scan-to-scan gap instead, so it errs "
                "only where the gap changes. The error is a pixel value, not "
                "a tear. Tom's Hardware reported in 2015 that NVIDIA's "
                "module predicts the next frame time largely from the "
                "previous one; using exactly the previous gap is this twin's "
                "simplification."
            ),
            expert=(
                f"First-order pixel, tau estimate {TAU_MS:g} ms. Tuned "
                f"{tuned:.2f} ms, held 20.8 ms: +{at_48:.0f}%. Variable: "
                "previous gap as predictor (simplified; NVIDIA's per Tom's "
                "Hardware 2015 is based largely on it)."
            ),
        ),
        limits=L(
            novice=(
                "A simplified pixel, with a response speed that is a guess. "
                "Real screens differ from one shade change to another, so "
                "read the percentages as the shape of the problem, not as "
                "any monitor's figures. An OLED screen changes much faster "
                "and is not what is drawn here."
            ),
            standard=(
                "LCD only. One time constant for every transition is an "
                "estimate, each frame is one step taken from rest, and no "
                "percentage here is a measurement of any monitor. OLED does "
                "not need overdrive in this form."
            ),
            expert="LCD, single estimated tau, no carry-over. Not a measurement.",
        ),
        sources=SOURCES,
    )
