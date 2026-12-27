"""Pure day engine for the Dell 14S and 16S.

``simulate(config)`` returns one day unplugged: boot, documents, a call, a
streamed film, a saved film, sleep. No FastAPI, no IO, no timers, no
randomness; the frontend owns the playback clock.

Each stretch draws ``platform + panel``. Where Dell tested this machine, this
processor and this workload, the platform figure is that claim minus the
estimated panel, so an LCD at 150 nits draws exactly the claim's watts
(``basis == "dell-claim"``). Where Dell tested the workload on another
processor only, that claim's figure is borrowed (``"borrowed"``). The boot,
the call and sleep are the twin's estimates (``"estimate"``).

The ledger: watt-hours drawn plus watt-hours left is 70 on every step.
"""

from __future__ import annotations

from .leveling import L
from .models import DayState
from .power import (
    BOOT_PLATFORM_W, CALL_PLATFORM_W, SLEEP_W, claim_for, claim_watts,
    panel_watts, remainder_watts,
)
from .profiles import BATTERY_WH, PROCESSOR_NAMES, TESTED

MACHINE_IDS = ("ds14260", "ds16260")
PANELS = ("lcd", "oled")
NITS = (150, 300)

DEFAULT_CONFIG = "ds14260-355-lcd-150"

#: Every configuration the day runs on: two processors, two panel kinds and
#: two brightnesses on each machine.
CONFIGS = tuple(
    f"{m}-{p}-{panel}-{nits}"
    for m in MACHINE_IDS for p in TESTED[m] for panel in PANELS for nits in NITS
)


def parse_config(config: str) -> tuple[str, str, str, int]:
    """``machine-processor-panel-nits``. Raises ``KeyError`` for an unknown id."""
    if config not in CONFIGS:
        raise KeyError(config)
    machine, processor, panel, nits = config.split("-")
    return machine, processor, panel, int(nits)


_ACTIVE = {
    "boot": ["soc", "memory", "ssd", "panel", "ec", "battery", "fan"],
    "productivity": ["soc", "memory", "ssd", "wifi", "panel", "battery"],
    "call": ["soc", "memory", "wifi", "panel", "speaker-left", "speaker-right", "battery"],
    "streaming": ["soc", "memory", "wifi", "panel", "speaker-left", "speaker-right", "battery"],
    "video": ["soc", "ssd", "panel", "speaker-left", "speaker-right", "battery"],
    "sleep": ["ec", "memory", "battery"],
}

#: (phase, label, seconds, UI dwell)
_DAY = (
    ("boot", "Unplugged at 70 Wh: boot and sign-in", 60, 2),
    ("productivity", "Documents and mail", 10_800, 4),
    ("call", "A video call", 3_600, 3),
    ("streaming", "A film streamed over Wi-Fi", 7_200, 3),
    ("video", "A film saved on the drive", 7_200, 3),
    ("sleep", "Lid closed overnight", 28_800, 2),
)

_DESCRIPTIONS = {
    "boot": L(
        standard=(
            "The charger comes out with the 3-cell pack at 70 Wh, the figure "
            "both product pages give. Firmware and sign-in are a short burst. "
            "Dell publishes no boot figure, so these watts are the twin's "
            "estimate."
        ),
        novice=(
            "The laptop is unplugged with a full battery, which holds 70 "
            "watt-hours. Both laptops hold exactly the same amount. Starting "
            "up takes a burst of power for a minute. Dell does not say how "
            "much, so the number shown is this twin's guess."
        ),
        expert="Pack 70 Wh (Dell). Boot watts: estimate.",
    ),
    "productivity": L(
        standard=(
            "Documents and mail, the workload of Dell's MobileMark 30 claim. "
            "Dell gives 24 hours for the 14S, tested on a Core Ultra 9 386H, "
            "and 14 hours for the 16S, on a Core Ultra 5 322: 2.92 W and "
            "5.00 W. The basis field says whether this processor is the one "
            "Dell tested."
        ),
        novice=(
            "Ordinary office work. Dell says the 14-inch laptop lasts 24 "
            "hours of it and the 16-inch one 14 hours, but the two were "
            "fitted with different processors. Divide the battery by the "
            "hours and you get the average power: 2.92 watts and 5.00 watts."
        ),
        expert="MM30: 14S 24 h (386H) = 2.92 W; 16S 14 h (322) = 5.00 W.",
    ),
    "call": L(
        standard=(
            "A video call: camera, microphones, Wi-Fi and the processor "
            "together. Dell quotes no battery figure for calls, so this draw "
            "is the twin's estimate and no claim is compared with it."
        ),
        novice=(
            "A video call uses the camera, the microphone, the wireless and "
            "the processor at once. Dell gives no battery time for calls, so "
            "the power shown here is only this twin's guess."
        ),
        expert="No Dell call claim; watts estimated.",
    ),
    "streaming": L(
        standard=(
            "A streamed film. Dell gives 18 hours for the 14S and 26 for the "
            "16S, both on a Core Ultra 7 355 at FHD and 150 nits: 3.89 W and "
            "2.69 W from the same 70 Wh. The bigger screen lasts longer, and "
            "nothing Dell names says why."
        ),
        novice=(
            "Watching a film from the internet. With the same processor and "
            "brightness, Dell says the 14-inch laptop lasts 18 hours and the "
            "16-inch one 26. That is 3.89 watts against 2.69, with the bigger "
            "screen using less. Dell's notes do not explain it."
        ),
        expert="Netflix: 3.89 W vs 2.69 W, both 355/FHD/150 nit. Unexplained.",
    ),
    "video": L(
        standard=(
            "A film played from the drive, the test behind the all-day "
            "figures: 39 hours on the 14S and 29 on the 16S, both Core Ultra "
            "7 355 at FHD and 150 nits, which is 1.79 W and 2.41 W. It is the "
            "lightest draw Dell quotes for either machine."
        ),
        novice=(
            "Playing a film already saved on the laptop is the gentlest test, "
            "and the source of the big numbers on the box: 39 hours for the "
            "14-inch and 29 for the 16-inch. That is 1.79 watts and 2.41 "
            "watts. Real work uses more."
        ),
        expert="Local video: 39 h = 1.79 W, 29 h = 2.41 W (355, FHD, 150 nit).",
    ),
    "sleep": L(
        standard=(
            "Lid shut, panel off. The draw is the twin's estimate; Dell "
            "publishes none. What is left in the pack plus everything drawn "
            "since the charger came out is 70 Wh."
        ),
        novice=(
            "The lid is closed and the screen is off, so very little power is "
            "used; the figure is a guess. Add what is left in the battery to "
            "what the day used and you get the 70 watt-hours it started with."
        ),
        expert="Sleep estimated. Ledger closes at 70 Wh.",
    ),
}


def _stretch(machine: str, processor: str, panel: str, nits: int, phase: str):
    """(platform watts, panel watts, basis, the claim used or None)."""
    screen = panel_watts(machine, panel, nits, phase)
    if phase == "sleep":
        return SLEEP_W, screen, "estimate", None
    if phase == "boot":
        return BOOT_PLATFORM_W[processor], screen, "estimate", None
    if phase == "call":
        return CALL_PLATFORM_W[processor], screen, "estimate", None
    own = claim_for(machine, phase, processor)
    claim = own or claim_for(machine, phase)
    return remainder_watts(claim), screen, "dell-claim" if own else "borrowed", claim


def simulate(config: str = DEFAULT_CONFIG) -> list[DayState]:
    """The day on one configuration, with the pack ledger run over it."""
    machine, processor, panel, nits = parse_config(config)
    states: list[DayState] = []
    drawn = 0.0
    elapsed = 0
    for i, (phase, label, seconds, dwell) in enumerate(_DAY):
        platform, screen, basis, claim = _stretch(machine, processor, panel, nits, phase)
        system = platform + screen
        drawn += system * seconds / 3600.0
        remaining = BATTERY_WH - drawn
        states.append(DayState(
            step=i,
            phase=phase,
            label=label,
            description=_DESCRIPTIONS[phase],
            active_regions=_ACTIVE[phase],
            platform_watts=round(platform, 4),
            panel_watts=round(screen, 4),
            system_watts=round(system, 4),
            drawn_wh=round(drawn, 4),
            battery_wh_remaining=round(remaining, 4),
            hours_left=round(remaining / system, 2),
            basis=basis,
            claim_hours=None if claim is None else claim["hours"],
            claim_watts=None if claim is None else claim_watts(claim["hours"]),
            claim_processor=None if claim is None else PROCESSOR_NAMES[claim["processor"]],
            elapsed_seconds=elapsed,
            duration_seconds=seconds,
            cycle_cost=dwell,
        ))
        elapsed += seconds
    return states
