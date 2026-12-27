"""What the shared chart components draw for DellDesksideAgenticAI.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The ledger is the policy layer: every action the agent requests is either
allowed and carried out or refused, and nothing is counted twice. The two
hero counters are the ones the twin exists to hold at zero."""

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

HERO_COUNTERS = [
    HeroCounterSpec(
        field="tokensSentToCloud",
        label="Tokens sent to cloud",
        unit="tokens",
        meaning="part of the task left the desk for a hosted model",
    ),
    HeroCounterSpec(
        field="actionsOutsidePolicy",
        label="Actions outside policy",
        unit="actions",
        meaning="a tool call ran that the policy did not allow",
    ),
]

REQUESTED = "Actions the agent requested"

POLICY_LEDGER = LedgerFlowSpec(
    id="policy",
    title="Every requested action is allowed or refused by the policy",
    unit="actions",
    rows=[
        LedgerRowSpec(source=REQUESTED, sink="Allowed and carried out", field="actionsAllowed"),
        LedgerRowSpec(source=REQUESTED, sink="Refused, not carried out", field="actionsRefused"),
    ],
    totals=[LedgerTotalSpec(node=REQUESTED, side="source", field="actionsRequested")],
)

CHARTS = [
    ChartSpec(
        fields=["actionsAllowed", "actionsRefused"],
        kind="stack",
        total="actionsRequested",
        unit="actions",
        title="Actions requested, by what the policy decided",
        labels=["allowed", "refused"],
    ),
    ChartSpec(fields=["tokensGenerated"], unit="tokens", labels=["tokens generated locally"]),
    ChartSpec(fields=["promptTokensRead"], unit="tokens", labels=["prompt tokens read locally"]),
    ChartSpec(fields=["localTokensPerSecond"], unit="tokens/s", labels=["local token rate"]),
    ChartSpec(fields=["tasksAhead"], unit="tasks", labels=["tasks ahead in the queue"]),
    ChartSpec(fields=["taskSeconds"], unit="s", labels=["time since the request"]),
    ChartSpec(fields=["cloudEquivalentUsd"], unit="USD", labels=["what a hosted API would have charged"]),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[POLICY_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(),
)
