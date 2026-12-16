"""What the shared chart components draw for DellSecureConnectGateway.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The trace counts connections, sessions and audit records and carries no
ledger that sums, so the three hero counters (the ones that exist to be
zero) and the charts carry the claim."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    TimelineSpec,
    Viz,
)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="inboundConnectionsFromDell",
        label="Inbound connections from Dell",
        unit="connections",
        meaning="a connection was opened from outside the firewall",
    ),
    HeroCounterSpec(
        field="inboundFirewallPortsOpened",
        label="Inbound firewall ports opened",
        unit="ports",
        meaning="the customer opened a port for traffic arriving from outside",
    ),
    HeroCounterSpec(
        field="sessionsWithoutPolicyApproval",
        label="Sessions without policy approval",
        unit="sessions",
        meaning="a remote session started before the customer's policy approved it",
    ),
]

CHARTS = [
    ChartSpec(fields=["outboundConnectionsOpen"], unit="connections", labels=["outbound connections open"]),
    ChartSpec(
        fields=["sessionsRequested", "sessionsApproved", "sessionsOpened"],
        unit="sessions",
        title="Remote sessions",
        labels=["requested", "approved", "opened"],
    ),
    ChartSpec(fields=["auditRecords"], unit="records", labels=["audit records"]),
    ChartSpec(fields=["telemetrySentMb"], unit="MB", labels=["telemetry sent"]),
    ChartSpec(fields=["approvalWaitMinutes"], unit="min", labels=["wait for approval"]),
    ChartSpec(fields=["elapsedMinutes"], unit="min", labels=["time since the fault"]),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, charts=CHARTS, timeline=TimelineSpec())

# drive-fails-during-gateway-restart (restart.py).
RESTART_VIZ = Viz(
    hero_counters=HERO_COUNTERS[:1],
    charts=[
        ChartSpec(
            fields=["alertsSent", "alertsReceived", "alertsLost"],
            unit="alerts",
            title="The drive alert",
            labels=["sent", "received", "lost"],
        ),
        ChartSpec(fields=["outboundConnectionsOpen"], unit="connections", labels=["outbound connections open"]),
        ChartSpec(fields=["minutesDegradedUnreported"], unit="min", labels=["degraded and unreported"]),
    ],
    timeline=TimelineSpec(),
)
