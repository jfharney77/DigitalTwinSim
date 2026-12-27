"""What the shared chart components draw for DellThunderboltDock.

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

ADAPTER = "AC adapter"
TUNNELS = "Tunnels to the dock"

LEDGERS = [
    LedgerFlowSpec(
        id="power",
        title="Where the adapter's output goes",
        unit="W",
        rows=[
            LedgerRowSpec(source=ADAPTER, sink="Laptop", field="hostWatts"),
            LedgerRowSpec(source=ADAPTER, sink="Downstream ports", field="downstreamWatts"),
            LedgerRowSpec(source=ADAPTER, sink="The dock itself", field="dockWatts"),
        ],
        totals=[LedgerTotalSpec(node=ADAPTER, side="source", field="adapterWatts")],
    ),
    LedgerFlowSpec(
        id="bandwidth",
        title="What the one cable carries from laptop to dock",
        unit="Gb/s",
        rows=[
            LedgerRowSpec(source=TUNNELS, sink="Displays", field="displayGbps"),
            LedgerRowSpec(source=TUNNELS, sink="USB", field="usbGbps"),
            LedgerRowSpec(source=TUNNELS, sink="PCIe", field="pcieGbps"),
            LedgerRowSpec(source=TUNNELS, sink="Ethernet", field="ethernetGbps"),
        ],
        totals=[LedgerTotalSpec(node=TUNNELS, side="source", field="tunnelledGbps")],
    ),
]

CHARTS = [
    ChartSpec(fields=["contractWatts"], unit="W", labels=["power contract"]),
    ChartSpec(
        fields=["hostWatts", "downstreamWatts", "dockWatts"],
        kind="stack",
        total="adapterWatts",
        unit="W",
        title="Adapter output, by where it goes",
        labels=["laptop", "downstream ports", "the dock itself"],
    ),
    ChartSpec(fields=["linkDownGbps", "tunnelledGbps"], unit="Gb/s", labels=["link capacity, laptop to dock", "carried, laptop to dock"]),
    ChartSpec(fields=["linkUpGbps", "upstreamGbps"], unit="Gb/s", labels=["link capacity, dock to laptop", "carried, dock to laptop"]),
    ChartSpec(fields=["displaysLit"], unit="displays", labels=["displays lit"]),
]

HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)


# --- DCI-202: the WD25, on two DisplayPort lanes beside USB ------------------

CABLE = "One USB-C cable, laptop to dock"

WD25_VIZ = Viz(
    ledgers=[
        LEDGERS[0],
        LedgerFlowSpec(
            id="bandwidth",
            title="What the one cable carries from laptop to dock",
            unit="Gb/s",
            rows=[
                LedgerRowSpec(source=CABLE, sink="Screens (DisplayPort lanes)", field="streamGbps"),
                LedgerRowSpec(source=CABLE, sink="USB", field="usbGbps"),
                LedgerRowSpec(source=CABLE, sink="Ethernet", field="ethernetGbps"),
            ],
            totals=[LedgerTotalSpec(node=CABLE, side="source", field="tunnelledGbps")],
        ),
    ],
    charts=[
        CHARTS[0],
        CHARTS[1],
        ChartSpec(fields=["streamBudgetGbps", "streamGbps"], unit="Gb/s", labels=["two lanes give", "screens reserve"]),
        CHARTS[-1],
    ],
    timeline=TimelineSpec(),
)
