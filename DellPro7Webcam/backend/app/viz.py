"""What the shared chart components draw for the Pro 7 Webcam twin.
Declarations only: every value drawn is read from the trace by field name."""

from __future__ import annotations

from twinkit.viz import ChartSpec, HeroCounterSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["snr", "snr2160p60", "snr2160p30", "snr1080p30", "snr720p30"],
        unit="",
        title="SNR as the room darkens: the active mode and each mode's curve",
        labels=["active mode", "2160p60", "2160p30", "1080p30", "720p30"],
    ),
    ChartSpec(fields=["sceneLux"], unit="lx", labels=["light on the face"]),
    ChartSpec(fields=["electrons"], unit="e-", labels=["electrons per output pixel"]),
    ChartSpec(fields=["exposureMs", "exposureLimitMs"], unit="ms", labels=["exposure", "exposure limit"]),
    ChartSpec(fields=["gainDb"], unit="dB", labels=["gain"]),
]

# No hero counter: the one this twin would show, exposure at the frame
# time, is a yes/no, and the Telemetry panel carries it.
HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The minute the 4K60 picture drops below SNR 20, because the frame time caps the light, is the one the twin exists to show.",
    ),
)

#: With Anti Flicker on, the SNR chart gains a fifth curve beside the four
#: modes: the active mode at the same light with the setting off.
VIZ_ANTI_FLICKER = VIZ.model_copy(update={"charts": [
    CHARTS[0].model_copy(update={
        "fields": [*CHARTS[0].fields, "snrFlickerOff"],
        "labels": [*CHARTS[0].labels, "active mode, anti-flicker off"],
    }),
    *CHARTS[1:],
], "timeline": TimelineSpec(
    longest_reason="The first minute below SNR 20 stays on screen longest: with anti-flicker on, the exposure cap is a whole number of flicker periods, or the frame time where those coincide.",
)})
