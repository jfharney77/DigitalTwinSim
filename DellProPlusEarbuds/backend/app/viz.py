"""What the shared chart components draw for DellProPlusEarbuds.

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

LIST = "Pairing list"

LEDGERS = [
    LedgerFlowSpec(
        id="pairing-list",
        title="Every paired host, by what it is doing",
        unit="hosts",
        rows=[
            LedgerRowSpec(source=LIST, sink="Heard", field="hostsHeard"),
            LedgerRowSpec(source=LIST, sink="Connected, not heard", field="hostsWaiting"),
            LedgerRowSpec(source=LIST, sink="Paired, no link", field="hostsNotLinked"),
        ],
        totals=[LedgerTotalSpec(node=LIST, side="source", field="hostsPaired")],
        note=(
            "Dell's limits are 8 paired devices and 2 simultaneous connections. "
            "One host heard at a time is the twin's claim. The hosts are invented for the example."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["hostsPaired", "hostsConnected", "hostsHeard"],
        unit="hosts",
        labels=["paired", "connected", "heard"],
    ),
    ChartSpec(
        fields=["hostsHeard", "hostsWaiting", "hostsNotLinked"],
        kind="stack",
        total="hostsPaired",
        unit="hosts",
        title="The pairing list on each step",
        labels=["heard", "connected, not heard", "paired, no link"],
    ),
    ChartSpec(
        fields=["hostsWanting"],
        unit="hosts",
        labels=["hosts that want the ears"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="hostsHeardBeyondOne",
        label="hosts heard beyond one",
        expected=0,
        unit="hosts",
        meaning="audio from two hosts reached the ears at once",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The step where the call takes the audio from the music is the one the twin exists to show.",
    ),
)
