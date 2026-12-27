"""What the shared chart components draw for DellConnectrixDCX7.

Declarations only. The ledger is the trace's own per-pair rates
(``flow_gbps``, one entry per zoned host and array port that hold a session)
set against the trace's own total (``io_gbps``); ``tests/test_viz.py`` holds
the total to the sum of the pairs on every step. The pair rates live in a
dict on each step, not in fields of their own, so the bands are passed as
per-step values read from that dict and nothing here computes a rate."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .anatomy import ANATOMY
from .models import FabricState

FABRIC = "Zoned I/O through the director"

_LABEL = {r.id: r.label for r in ANATOMY.regions}

CHARTS = [
    ChartSpec(fields=["ioGbps"], unit="Gb/s", labels=["I/O through the fabric"]),
    ChartSpec(
        fields=["victimStallMicrosPerSec"], unit="µs/s",
        labels=["neighbour waiting for credit"],
    ),
    ChartSpec(fields=["devicesLoggedIn"], unit="devices", labels=["devices logged in to the fabric"]),
    ChartSpec(fields=["zonesActive"], unit="zones", labels=["zones in force"]),
    ChartSpec(fields=["portLogins"], unit="sessions", labels=["host-to-array sessions"]),
    ChartSpec(fields=["framesDiscardedByZoning"], unit="frames", labels=["frames discarded by zoning"]),
    ChartSpec(fields=["framesOutsideZone"], unit="frames", labels=["frames delivered outside a zone"]),
    ChartSpec(fields=["framesSentWithoutCredit"], unit="frames", labels=["frames sent without a credit"]),
]


def _pair_label(key: str) -> str:
    host, _, target = key.partition(">")
    return f"{_LABEL.get(host, host)} to {_LABEL.get(target, target)}"


def viz_for(trace: list[FabricState]) -> Viz:
    """The declaration for one trace: a band per zoned pair that ever carries
    I/O, in the order the trace first names them."""
    pairs: list[str] = []
    for state in trace:
        for key in state.flow_gbps:
            if key not in pairs:
                pairs.append(key)
    ledger = LedgerFlowSpec(
        id="zoned-io",
        title="Every gigabit crosses between a host and the one array port it is zoned with",
        unit="Gb/s",
        rows=[
            LedgerRowSpec(
                source=FABRIC, sink=_pair_label(key),
                values=[state.flow_gbps.get(key, 0.0) for state in trace],
            )
            for key in pairs
        ],
        totals=[LedgerTotalSpec(node=FABRIC, side="source", field="ioGbps")],
        note="There is no band between a host and a port outside its zone, because no frame is delivered there.",
    )
    return Viz(ledgers=[ledger], charts=CHARTS, timeline=TimelineSpec())
