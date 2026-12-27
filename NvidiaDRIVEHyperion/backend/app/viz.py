"""What the shared chart components draw for NvidiaDRIVEHyperion: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="secondsWithoutASafeController",
        label="seconds without a safe controller",
        meaning="the car was moving with no healthy, verified computer aboard",
        unit="s",
    ),
    HeroCounterSpec(
        field="singlePointsOfFailure",
        label="single points of failure",
        meaning="one part could fail and take both channels with it",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the minimal-risk manoeuvre that stops the vehicle"),
)

# The failure scenario's trace (app/doublefault.py) draws the same two
# counters; its longest step is a different one.
DOUBLE_FAULT_VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the in-lane stop by the vehicle's own brake controller"),
)

# The wrong-answer trace (app/wrongoutput.py): the same two counters, which
# both stay at zero and cannot see this fault.
WRONG_OUTPUT_VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the stop, whoever is making it"),
)
