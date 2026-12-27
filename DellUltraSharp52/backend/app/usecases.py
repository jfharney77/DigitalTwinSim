"""Use-case build sheets for the U5226KW monitor twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Pixel counts are arithmetic on Dell's resolution;
watts are the twin's illustrative arithmetic unless labelled as Dell's
figure. The three desks are representative, not reported deployments; Dell
names traders, data scientists, engineers and executives as the intended
users (as reported by MacRumors)."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="trading-desk",
        title="A trading desk: four machines, one pane of glass",
        summary=(
            L(
                standard=(
                    "A work laptop, a market-data workstation, a second laptop and "
                    "a small PC on a separate network, all visible at once. The "
                    "desk the twin's trace plays."
                ),
                novice=(
                    "Four computers are all in view at the same time: a work "
                    "laptop, a powerful desktop showing market prices, a second "
                    "laptop, and a small PC that is kept on a separate network. "
                    "This is the desk that the twin's playback shows."
                ),
                expert=(
                    "Work laptop, market-data workstation, second laptop and an "
                    "isolated-network mini PC, all visible at once: the trace's "
                    "desk."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A desk like this has usually meant a wall of monitors: one "
                        "or two per machine, a keyboard for each or a separate KVM "
                        "box, and a dock for the laptop. The monitor replaces the "
                        "wall with one panel cut two by two. Each machine gets "
                        "3072 x 1280, about a 26-inch screen, and one keyboard "
                        "moves between them."
                    ),
                    novice=(
                        "A desk like this has usually meant a wall of monitors, with "
                        "one or two for each computer. It has meant a keyboard for each "
                        "computer or a separate box for sharing one keyboard between "
                        "them, and a docking station for the laptop. This monitor "
                        "replaces the wall with a single screen cut into four, two "
                        "across and two down. Each computer gets a rectangle of 3072 by "
                        "1280 pixels, which is about the size of a 26-inch screen. One "
                        "keyboard moves between the four."
                    ),
                    expert=(
                        "Normally a wall of monitors, per-machine keyboards or a KVM "
                        "box, and a dock. Here one panel cut two by two: 3072 x 1280 "
                        "each, about 26 inches, one keyboard moving between them."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The arithmetic to check before buying is the pixel "
                        "ledger. Four regions share 15,728,640 pixels, so each "
                        "machine has 3.9 million, less than half of one 4K "
                        "monitor. That suits charts, blotters and terminals and "
                        "does not suit a machine that needs a large desktop of "
                        "its own. The second check is the cabling: seven cables "
                        "to the monitor, and the second laptop on its own "
                        "charger."
                    ),
                    novice=(
                        "The sum to check before buying is the count of pixels, the "
                        "dots that make up the picture. The four rectangles share "
                        "15,728,640 pixels. So each computer has about 3.9 million, "
                        "which is less than half of what one ordinary 4K monitor has. "
                        "That is fine for price charts, lists of trades and text "
                        "windows. It is not fine for a computer that needs a large "
                        "desktop to itself. The second thing to check is the cables. "
                        "Seven cables run to the monitor, and the second laptop still "
                        "needs its own charger."
                    ),
                    expert=(
                        "Check the pixel ledger: four regions share 15,728,640 pixels, "
                        "3.9 million each, under half a 4K monitor. Fine for charts, "
                        "blotters and terminals, not for a large desktop. Then the "
                        "cabling: seven cables, and the second laptop on its own "
                        "charger."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "One caution is the twin's reading, not Dell's statement: "
                        "the Ethernet port sits behind the hub and so follows the "
                        "keyboard. A machine that must never leave its network "
                        "should be wired directly."
                    ),
                    novice=(
                        "One warning here is this twin's own reading and not something "
                        "Dell has stated. The wired network socket is connected inside "
                        "the monitor in the same way as the keyboard, so it goes "
                        "wherever the keyboard goes. A computer that must never leave "
                        "its network should have a network cable plugged straight into "
                        "it."
                    ),
                    expert=(
                        "One caution, the twin's reading and not Dell's: Ethernet sits "
                        "behind the hub and follows the keyboard. Wire directly any "
                        "machine that must not leave its network."
                    ),
                )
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
            L(
                standard=(
                    "A hot desk or a home office: the monitor, a keyboard, a "
                    "mouse, and whatever laptop arrives. One cable, no dock, and "
                    "the panel divided for one computer with iMST."
                ),
                novice=(
                    "This is a shared desk in an office, or a desk at home. On it "
                    "are the monitor, a keyboard, a mouse, and whichever laptop "
                    "turns up. There is one cable and no docking station. The "
                    "screen is divided up for the one laptop using a feature called "
                    "iMST, which makes the parts of the screen act like separate "
                    "monitors."
                ),
                expert=(
                    "Hot desk or home office: monitor, keyboard, mouse and any "
                    "laptop. One cable, no dock, panel partitioned for one computer "
                    "with iMST."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "This is the dock replacement in its plainest form. The "
                        "laptop's charger stays in the bag, and the Thunderbolt "
                        "cable brings up to 140 W (Dell's figure), the whole "
                        "panel, the keyboard and mouse, a webcam and 2.5 Gb "
                        "Ethernet. Nothing else is plugged into the laptop."
                    ),
                    novice=(
                        "This is the simplest case of the monitor standing in for a "
                        "docking station. The laptop's charger stays in the bag. The "
                        "one Thunderbolt cable brings the laptop up to 140 watts of "
                        "power, by Dell's figure. The same cable connects it to the "
                        "whole screen, the keyboard and mouse, a webcam and a wired "
                        "network at 2.5 gigabits per second. Nothing else is plugged "
                        "into the laptop."
                    ),
                    expert=(
                        "The plain dock replacement: the Thunderbolt cable brings up to "
                        "140 W (Dell), the whole panel, keyboard and mouse, webcam and "
                        "2.5 GbE. Nothing else is plugged in."
                    ),
                )
            ),
            (
                L(
                    standard=(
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
                    novice=(
                        "One desktop that is 6144 by 2560 pixels is so wide that "
                        "arranging windows on it is awkward. A feature called internal "
                        "multi-stream transport is there for that. The laptop sees the "
                        "parts of the screen as separate monitors, and windows snap "
                        "into place inside each part. The limits come from the socket. "
                        "The picture travels as a DisplayPort 1.4 signal. So showing "
                        "the whole screen 120 times a second works only if the laptop "
                        "supports Display Stream Compression, a way of squeezing the "
                        "picture. And a laptop that wants more than 140 watts when it "
                        "is working hard will not get it here. For that laptop, the 300 "
                        "watt docking station in the DellThunderboltDock twin is still "
                        "the answer."
                    ),
                    expert=(
                        "A single 6144 x 2560 desktop is awkward, hence iMST: "
                        "partitions appear as separate monitors and windows snap within "
                        "them. Limits are the port's: a DisplayPort 1.4 stream, so full "
                        "panel at 120 Hz needs DSC on the laptop, and no more than 140 "
                        "W. Above that, the DellThunderboltDock twin's 300 W dock."
                    ),
                )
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
            L(
                standard=(
                    "Email and meetings on the laptop, builds and simulation on "
                    "the tower, side by side on two halves of the panel with one "
                    "keyboard."
                ),
                novice=(
                    "The engineer does email and meetings on the laptop, and the "
                    "heavy work of building software and running simulations on a "
                    "tower computer. The two appear side by side on the two halves "
                    "of the screen, and one keyboard serves both."
                ),
                expert=(
                    "Laptop for email and meetings, tower for builds and "
                    "simulation, on two halves with one keyboard."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Two regions of 3072 x 2560 are each the equivalent of a "
                        "31-inch monitor, larger than most people's second "
                        "screen, with no gap between them. The laptop is on "
                        "Thunderbolt and the tower on DisplayPort plus a USB-C "
                        "upstream cable: three cables in all."
                    ),
                    novice=(
                        "Each half of the screen is 3072 by 2560 pixels. That is the "
                        "same as a 31-inch monitor, which is bigger than most people's "
                        "second screen, and there is no gap between the two halves. The "
                        "laptop connects with the Thunderbolt cable. The tower connects "
                        "with a DisplayPort cable for its picture, and with a USB-C "
                        "cable so that the keyboard can reach it. That makes three "
                        "cables altogether."
                    ),
                    expert=(
                        "Two 3072 x 2560 regions, each a 31-inch equivalent with no "
                        "gap. Laptop on Thunderbolt; tower on DisplayPort plus USB-C "
                        "upstream. Three cables."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Two details decide whether this is comfortable. Half the "
                        "panel at 120 Hz is about 28.3 Gb/s raw, just over "
                        "DisplayPort 1.4's 25.92, so the tower's link uses light "
                        "compression or 8-bit colour. And the keyboard switch is "
                        "a USB re-plug, so the webcam belongs to whichever "
                        "machine has the keyboard: start the call on the machine "
                        "you intend to stay on."
                    ),
                    novice=(
                        "Two details decide whether this setup is comfortable to use. "
                        "The first is about the tower's picture. Half the screen shown "
                        "120 times a second takes about 28.3 gigabits per second, which "
                        "is just over the 25.92 that a DisplayPort 1.4 cable can carry. "
                        "So the tower's picture is either squeezed slightly or shown "
                        "with a little less colour detail (8-bit colour). The second is "
                        "about the keyboard. Moving it to the other computer works like "
                        "unplugging a USB device and plugging it in again, and the "
                        "webcam moves with it. The webcam belongs to whichever computer "
                        "has the keyboard. So start a video call on the computer you "
                        "intend to stay on."
                    ),
                    expert=(
                        "Two details. Half the panel at 120 Hz is about 28.3 Gb/s raw "
                        "against DisplayPort 1.4's 25.92, so the tower's link uses "
                        "light compression or 8-bit colour. And a KVM switch is a USB "
                        "re-plug, so the webcam follows the keyboard: start the call on "
                        "the machine you will stay on."
                    ),
                )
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
