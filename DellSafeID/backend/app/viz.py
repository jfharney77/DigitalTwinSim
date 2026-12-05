"""What the shared chart components draw for DellSafeID.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: it counts bytes in four places that are not parts of one
total."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["credentialBytesInVault"], unit="bytes", labels=["credential bytes inside ControlVault"]),
    ChartSpec(fields=["credentialBytesInTpm"], unit="bytes", labels=["credential bytes inside the TPM"]),
    ChartSpec(
        fields=["credentialBytesOnHost", "credentialBytesCrossedToHost"],
        unit="bytes",
        labels=["credential bytes on the host", "credential bytes that crossed to the host"],
    ),
    ChartSpec(fields=["referenceBytesOnHost"], unit="bytes", labels=["handle and reference bytes on the host"]),
    ChartSpec(fields=["sessionBytesOnHost"], unit="bytes", labels=["session bytes on the host"]),
    ChartSpec(fields=["malwareReadGb"], unit="GB", labels=["host memory and drive read by malware"]),
    ChartSpec(fields=["credentialBytesFound"], unit="bytes", labels=["credential bytes the malware found"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
