"""What the shared chart components draw for DellPro5WirelessSpeakerphone.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

RATED = "Full charge"

LEDGERS = [
    LedgerFlowSpec(
        id="battery-energy",
        title="The battery's 11.84 Wh, by what became of it",
        unit="Wh",
        rows=[
            LedgerRowSpec(source=RATED, sink="Still in the battery", field="batteryWh"),
            LedgerRowSpec(source=RATED, sink="Used on calls", field="usedWh"),
        ],
        totals=[LedgerTotalSpec(node=RATED, side="source", field="ratedWh")],
        note=(
            "Dell lists the capacity as 3200 with no unit and 12 hours of talk. The watt-hours "
            "assume 3,200 mAh at 3.7 V, which is the twin's reading; the share used does not depend on it."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["seatsInsidePickupRange", "seatsInsideCriticalDistance"],
        unit="seats",
        title="In range, and close enough",
        labels=["inside Dell's 2.5 m pickup range", "inside the room's critical distance (estimate)"],
    ),
    ChartSpec(
        fields=["worstDrrDb"],
        unit="dB",
        labels=["direct-to-reverberant ratio at the farthest seat (estimate)"],
    ),
    ChartSpec(
        fields=["batteryPct"],
        unit="%",
        labels=["charge left (Dell's 12 talk hours)"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="seatsInsideCriticalDistance",
        label="seats inside the critical distance",
        expected=0,
        unit="seats",
        meaning="a talker's voice reaches the microphones louder than its own echo off the room",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The step where four people are all in range and none is close enough is the one the twin exists to show.",
    ),
)
