"""What the link has left for an external drive (TI-025).

The screens, the USB devices and Ethernet take their share of the link first;
a drive on a downstream port gets at most what remains, and never more than the
PCIe tunnel carries. This module is pure: it reads the trace and the engine's
own constants and adds nothing to either. ``GET /api/drive-budget`` serves it,
so ``GET /api/dock`` is untouched.

What is sourced and what is not:

* 80 / 80 and 120 / 40 Gb/s, and 64 Gb/s of PCIe, are Intel's (Thunderbolt 5
  technology brief).
* 32 Gb/s per 4K 120 Hz screen, 0.5 Gb/s of USB and 2.5 Gb/s of Ethernet
  traffic are the twin's illustrative figures. With compression a screen takes
  far less.
* No reservation is modelled. A USB4 connection manager may hold bandwidth for
  DisplayPort beyond what is in use and allocates at most 90 percent of a link
  explicitly (Microsoft,
  https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/usb4-design-details-and-general-requirements),
  so the remainder here is a ceiling, not a promise.
"""

from __future__ import annotations

from .engine import DISPLAY_4K120_GBPS, LINK_BOOST, LINK_SYMMETRIC, simulate
from .leveling import L
from .models import DriveBudget, ScreenPreview, StepCeiling

#: PCIe over Thunderbolt 5 (Intel's technology brief).
PCIE_TUNNEL_GBPS = 64.0

#: The trace's own USB and Ethernet traffic once both are running. Illustrative.
USB_GBPS = 0.5
ETHERNET_GBPS = 2.5

LINK_MODES = {"symmetric": LINK_SYMMETRIC, "boost": LINK_BOOST}


def link_mode_for(screens: int) -> str:
    """The mode the twin's link takes: Boost once the screens no longer fit in
    the symmetric link."""
    fits = screens * DISPLAY_4K120_GBPS <= LINK_SYMMETRIC[0]
    return "symmetric" if fits else "boost"


def _ceiling(link_down: float, display: float, usb: float, ethernet: float) -> float:
    left = link_down - display - usb - ethernet
    return round(max(0.0, min(left, PCIE_TUNNEL_GBPS)), 3)


def drive_ceiling(screens: int, link_mode: str) -> float:
    """The most a drive can be written to, Gb/s, with ``screens`` 4K 120 Hz
    screens lit and the trace's USB and Ethernet traffic running."""
    if link_mode not in LINK_MODES:
        raise ValueError(f"unknown link mode {link_mode!r}")
    down = LINK_MODES[link_mode][0]
    display = screens * DISPLAY_4K120_GBPS
    if screens < 0 or display + USB_GBPS + ETHERNET_GBPS > down:
        raise ValueError(f"{screens} screens do not fit in the {link_mode} link")
    return _ceiling(down, display, USB_GBPS, ETHERNET_GBPS)


def screen_previews() -> list[ScreenPreview]:
    rows = []
    for screens in (1, 2, 3):
        mode = link_mode_for(screens)
        down, up = LINK_MODES[mode]
        rows.append(
            ScreenPreview(
                screens=screens,
                link_mode=mode,
                link_down_gbps=down,
                link_up_gbps=up,
                display_gbps=screens * DISPLAY_4K120_GBPS,
                usb_gbps=USB_GBPS,
                ethernet_gbps=ETHERNET_GBPS,
                ceiling_gbps=drive_ceiling(screens, mode),
            )
        )
    return rows


def step_ceilings() -> list[StepCeiling]:
    """The same arithmetic on every step of the trace, from the step's own
    traffic, so it follows whatever is lit at that moment."""
    return [
        StepCeiling(
            step=s.step,
            ceiling_gbps=_ceiling(
                s.link_down_gbps, s.display_gbps, s.usb_gbps, s.ethernet_gbps
            ),
            down_free_gbps=round(s.link_down_gbps - s.tunnelled_gbps, 3),
            up_free_gbps=round(s.link_up_gbps - s.upstream_gbps, 3),
        )
        for s in simulate()
    ]


ORDER_NOTE = L(
    novice=(
        "Think of the cable as a road with a fixed number of lanes. The "
        "screens get their space first, because a picture cannot wait. The "
        "keyboard, webcam and network take a little more. A drive you are "
        "backing up to gets only what is left over. In this model, adding a "
        "third screen leaves the drive more room than two screens did: the "
        "third screen makes the dock turn the cable to send more one way, and "
        "that new room is bigger than what the screen uses."
    ),
    plain=(
        "Screens take their share of the link first, then USB and Ethernet, "
        "and the drive gets at most what is left. With two screens that is "
        "13 Gb/s. A third screen switches on Bandwidth Boost, which widens "
        "the path to the dock by more than the screen uses, so the drive's "
        "ceiling rises to 21 Gb/s. This is this model's result."
    ),
    standard=(
        "The screens take their share of the link first, USB and Ethernet "
        "next, and a drive on a downstream port can have at most what is left. "
        "In this model the third screen raises that ceiling, from 13 to "
        "21 Gb/s, because it turns on Bandwidth Boost: the link gains 40 Gb/s "
        "towards the dock and the screen takes 32. Real hardware may engage "
        "Boost at a different point."
    ),
    technical=(
        "Ceiling = min(link down - DisplayPort - USB - Ethernet, 64 PCIe): "
        "45, 13, 21 Gb/s for 1, 2, 3 screens. Third screen: +40 Gb/s of Boost "
        "against 32 Gb/s of pixels. Model result."
    ),
    expert="min(down - DP - USB - ETH, 64): 45 / 13 / 21 Gb/s. Boost +40 > DP +32.",
)

STREAM_NOTE = L(
    novice=(
        "The figure of 32 gigabits a second for each screen is a round number "
        "this twin chose for a sharp, fast screen sent without any squeezing. "
        "Laptops can compress the picture before sending it, and then each "
        "screen takes far less, which would leave much more for the drive. "
        "Dell and Intel did not give us this figure."
    ),
    plain=(
        "32 Gb/s for each 4K 120 Hz screen is the twin's illustrative figure "
        "for an uncompressed picture. With Display Stream Compression a screen "
        "takes far less, and the drive's share grows accordingly."
    ),
    standard=(
        "32 Gb/s per 4K 120 Hz screen is illustrative and uncompressed. With "
        "Display Stream Compression a screen takes far less, so these ceilings "
        "are for the heavy case."
    ),
    technical=(
        "32 Gb/s per stream: illustrative, uncompressed. DSC cuts it sharply."
    ),
    expert="32 Gb/s/stream illustr., no DSC.",
)

RESERVE_NOTE = L(
    novice=(
        "The striped part is the most that could still be used, not a promise. "
        "The laptop's software may set some room aside for the screens or for "
        "other things even when they are not using it, and this twin does not "
        "copy that. The drive's own electronics also have a top speed, which "
        "may be lower than anything shown here."
    ),
    plain=(
        "Read the striped remainder as a ceiling. The laptop's software may "
        "hold bandwidth for the screens beyond what they use, and this twin "
        "does not model that. The drive's own controller may also be slower "
        "than the link."
    ),
    standard=(
        "The hatched remainder is a ceiling on the link, not a promise. USB4 "
        "software may reserve DisplayPort bandwidth that is not in use and "
        "does not explicitly allocate more than 90 percent of a link "
        "(Microsoft); neither is modelled. A real drive is also limited by its "
        "own controller."
    ),
    technical=(
        "Remainder is an upper bound: DP reservation and the connection "
        "manager's 90 percent allocation limit are not modelled; drive "
        "controller limits apply."
    ),
    expert="Upper bound; no DP reservation or 90% limit modelled.",
)

PRICE_NOTE = L(
    novice=(
        "Boost has a price. The extra room towards the dock is taken from the "
        "path back to the laptop, which shrinks to half. Copying files from "
        "the drive to the laptop travels on that returning path, along with "
        "the webcam's picture and anything arriving from the network."
    ),
    plain=(
        "The price of Boost is on the way back: the path to the laptop halves, "
        "from 80 to 40 Gb/s. Reading from the drive, the webcam and incoming "
        "network traffic all share it."
    ),
    standard=(
        "Boost's price is the return path, which halves from 80 to 40 Gb/s. "
        "Reading from the drive uses that direction, with the webcam and "
        "incoming network traffic."
    ),
    technical=(
        "Return path 80 to 40 Gb/s under Boost; drive reads, webcam and ingress "
        "share it."
    ),
    expert="Upstream 80 to 40 Gb/s under Boost.",
)


def drive_budget() -> DriveBudget:
    return DriveBudget(
        pcie_limit_gbps=PCIE_TUNNEL_GBPS,
        stream_gbps=DISPLAY_4K120_GBPS,
        screens=screen_previews(),
        steps=step_ceilings(),
        order_note=ORDER_NOTE,
        stream_note=STREAM_NOTE,
        reserve_note=RESERVE_NOTE,
        price_note=PRICE_NOTE,
    )
