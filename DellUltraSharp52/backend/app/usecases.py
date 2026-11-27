"""Use-case build sheets for the U5226KW monitor twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Pixel counts are arithmetic on Dell's resolution;
watts are the twin's illustrative arithmetic unless labelled as Dell's
figure. The three desks are representative, not reported deployments; Dell
names traders, data scientists, engineers and executives as the intended
users (as reported by MacRumors)."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="trading-desk",
        title="A trading desk: four machines, one pane of glass",
        summary=(
            "A work laptop, a market-data workstation, a second laptop and "
            "a small PC on a separate network, all visible at once. The "
            "desk the twin's trace plays."
        ),
        narrative=[
            (
                "A desk like this has usually meant a wall of monitors: one "
                "or two per machine, a keyboard for each or a separate KVM "
                "box, and a dock for the laptop. The monitor replaces the "
                "wall with one panel cut two by two. Each machine gets "
                "3072 x 1280, about a 26-inch screen, and one keyboard "
                "moves between them."
            ),
            (
                "The arithmetic to check before buying is the pixel "
                "ledger. Four regions share 15,728,640 pixels, so each "
                "machine has 3.9 million, less than half of one 4K "
                "monitor. That suits charts, blotters and terminals and "
                "does not suit a machine that needs a large desktop of "
                "its own. The second check is the cabling: seven cables "
                "to the monitor, and the second laptop on its own "
                "charger."
            ),
            (
                "One caution is the twin's reading, not Dell's statement: "
                "the Ethernet port sits behind the hub and so follows the "
                "keyboard. A machine that must never leave its network "
                "should be wired directly."
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="ips-black-6k", qty=1,
                        rationale="The one monitor on the desk."),
            UseCaseItem(category_id="single-cable", option_id="tb4-upstream", qty=1,
                        rationale="The work laptop: charged, shown and connected on one cable."),
            UseCaseItem(category_id="video-inputs", option_id="dp14-input", qty=2,
                        rationale="The workstation and the small PC; a quarter of the panel fits DisplayPort 1.4 uncompressed."),
            UseCaseItem(category_id="video-inputs", option_id="hdmi21-input", qty=1,
                        rationale="The second laptop."),
            UseCaseItem(category_id="usb-upstream", option_id="usbc-upstream", qty=3,
                        rationale="One per computer that is not on Thunderbolt, or the keyboard cannot reach it."),
            UseCaseItem(category_id="partitioning", option_id="pbp-4", qty=1,
                        rationale="Four regions of 3072 x 1280."),
            UseCaseItem(category_id="kvm", option_id="kvm-4", qty=1,
                        rationale="One keyboard and mouse for all four."),
            UseCaseItem(category_id="deleted", option_id="no-extra-monitors", qty=1,
                        rationale="Three monitors that are not bought, mounted or powered."),
        ],
        outcomes=[
            Stat(label="Monitors / docks / keyboards", value="1 / 0 / 1 (conventional desk: 4 / 2 / 4)"),
            Stat(label="Pixels per computer", value="3,932,160 (3072 x 1280)"),
            Stat(label="Cables to the monitor", value="7"),
            Stat(label="Laptops charged by the monitor", value="1 of 2"),
        ],
    ),
    UseCase(
        id="laptop-only-desk",
        title="One laptop and nothing else on the desk",
        summary=(
            "A hot desk or a home office: the monitor, a keyboard, a "
            "mouse, and whatever laptop arrives. One cable, no dock, and "
            "the panel divided for one computer with iMST."
        ),
        narrative=[
            (
                "This is the dock replacement in its plainest form. The "
                "laptop's charger stays in the bag, and the Thunderbolt "
                "cable brings up to 140 W (Dell's figure), the whole "
                "panel, the keyboard and mouse, a webcam and 2.5 Gb "
                "Ethernet. Nothing else is plugged into the laptop."
            ),
            (
                "A single 6144 x 2560 desktop is awkward to arrange "
                "windows on, which is what internal multi-stream "
                "transport is for: the laptop sees the partitions as "
                "separate monitors and windows snap inside them. The "
                "limits are the port's. The picture is a DisplayPort 1.4 "
                "stream, so the full panel at 120 Hz depends on the "
                "laptop supporting Display Stream Compression, and a "
                "laptop that wants more than 140 W under load will not "
                "get it here. For that laptop the DellThunderboltDock "
                "twin's 300 W dock is still the answer."
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="ips-black-6k", qty=1,
                        rationale="The whole panel for one computer: 15,728,640 pixels."),
            UseCaseItem(category_id="single-cable", option_id="tb4-upstream", qty=1,
                        rationale="The only cable on the desk that goes to the laptop."),
            UseCaseItem(category_id="single-cable", option_id="full-panel-on-dp14", qty=1,
                        rationale="56.6 Gb/s of pixels on a 25.92 Gb/s link: check the laptop supports DSC."),
            UseCaseItem(category_id="partitioning", option_id="imst", qty=1,
                        rationale="Partitions presented to the one laptop as separate monitors."),
            UseCaseItem(category_id="network", option_id="gbe-25", qty=1,
                        rationale="Wired network without an adapter on the laptop."),
            UseCaseItem(category_id="power", option_id="internal-psu", qty=1,
                        rationale="The monitor's supply is also the laptop's charger."),
            UseCaseItem(category_id="deleted", option_id="no-dock", qty=1,
                        rationale="Power, display, USB and network all come from the monitor."),
        ],
        outcomes=[
            Stat(label="Cables to the laptop", value="1"),
            Stat(label="Charging (Dell's figure)", value="Up to 140 W"),
            Stat(label="Compression needed for the full panel on DP 1.4", value="At least 2.18 : 1 (arithmetic)"),
            Stat(label="Docks on the desk", value="0"),
        ],
    ),
    UseCase(
        id="engineer-two-machines",
        title="An engineer with a laptop and a workstation",
        summary=(
            "Email and meetings on the laptop, builds and simulation on "
            "the tower, side by side on two halves of the panel with one "
            "keyboard."
        ),
        narrative=[
            (
                "Two regions of 3072 x 2560 are each the equivalent of a "
                "31-inch monitor, larger than most people's second "
                "screen, with no gap between them. The laptop is on "
                "Thunderbolt and the tower on DisplayPort plus a USB-C "
                "upstream cable: three cables in all."
            ),
            (
                "Two details decide whether this is comfortable. Half the "
                "panel at 120 Hz is about 28.3 Gb/s raw, just over "
                "DisplayPort 1.4's 25.92, so the tower's link uses light "
                "compression or 8-bit colour. And the keyboard switch is "
                "a USB re-plug, so the webcam belongs to whichever "
                "machine has the keyboard: start the call on the machine "
                "you intend to stay on."
            ),
        ],
        config=[
            UseCaseItem(category_id="single-cable", option_id="tb4-upstream", qty=1,
                        rationale="The laptop: one cable, charged."),
            UseCaseItem(category_id="video-inputs", option_id="dp14-input", qty=1,
                        rationale="The tower's graphics card."),
            UseCaseItem(category_id="usb-upstream", option_id="usbc-upstream", qty=1,
                        rationale="The tower's path to the keyboard."),
            UseCaseItem(category_id="partitioning", option_id="pbp-2", qty=1,
                        rationale="Two regions of 3072 x 2560."),
            UseCaseItem(category_id="kvm", option_id="kvm-4", qty=1,
                        rationale="One keyboard between the two machines."),
            UseCaseItem(category_id="downstream", option_id="usb-c-27w", qty=1,
                        rationale="A webcam or a phone on the front panel."),
        ],
        outcomes=[
            Stat(label="Pixels per computer", value="7,864,320 (3072 x 2560, about 31 inches)"),
            Stat(label="Cables to the monitor", value="3"),
            Stat(label="Monitors / docks / keyboards", value="1 / 0 / 1"),
            Stat(label="Half-panel stream on DP 1.4", value="28.3 Gb/s raw against 25.92: 1.09 : 1"),
        ],
    ),
]
