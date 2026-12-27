"""Use-case build sheets for the SD25TB5 dock twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Watts and rates in the outcomes are the twin's
illustrative arithmetic unless they are labelled as Dell's figure, the USB
standard's, or a reviewer's measurement. The three desks are representative,
not reported deployments."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="workstation-desk",
        title="A mobile workstation that needs all 300 W",
        summary=(
            "An engineer's Dell Pro Max laptop, three 4K 120 Hz monitors "
            "and a fast drive, on one cable. The desk the dock was built "
            "for, and the trace this twin plays."
        ),
        narrative=[
            L(
                standard=(
                    "A mobile workstation rendering or simulating can draw far "
                    "more than the 240 W the USB standard allows a cable to "
                    "carry. Until now that meant a barrel-jack charger beside "
                    "the dock, or a dock with two cables. Dell's answer here is "
                    "a single cable and a contract of up to 300 W, available to "
                    "its own recent Thunderbolt 5 Pro Max laptops. The "
                    "mechanism beyond 240 W is Dell's and is not published; "
                    "what can be said is that the laptop reaches it by climbing "
                    "the standard ladder first."
                ),
                novice=(
                    "A mobile workstation is a powerful laptop for engineering work. "
                    "When it is producing images or running simulations it can use "
                    "far more than 240 watts, which is the most the USB standard lets "
                    "a cable carry. Until now that meant keeping a separate charger "
                    "with its own round plug beside the dock, or using a dock with "
                    "two cables. Dell's answer here is a single cable and an agreed "
                    "power level of up to 300 watts, offered to its own recent Pro "
                    "Max laptops with Thunderbolt 5. How it goes beyond 240 watts is "
                    "Dell's own method and is not published. What can be said is that "
                    "the laptop gets there by first climbing through the standard "
                    "power levels."
                ),
                expert=(
                    "A workstation under load exceeds the USB standard's 240 W per "
                    "cable, which used to mean a barrel charger or a two-cable dock. "
                    "Here: one cable, up to 300 W for recent Thunderbolt 5 Pro Max "
                    "laptops. The mechanism past 240 W is unpublished; it is reached "
                    "by climbing the standard ladder first."
                ),
            ),
            L(
                standard=(
                    "The displays are the other half of the desk. Three "
                    "uncompressed 4K 120 Hz streams come to about 96 Gb/s, so "
                    "the link runs in Bandwidth Boost, 120 Gb/s towards the "
                    "dock and 40 Gb/s back. A backup to a drive on a downstream "
                    "Thunderbolt 5 port and the wired network fit in what is "
                    "left. At the trace's peak the adapter supplies 314.5 W of "
                    "its 330 W, and 18 W of that stays in the dock."
                ),
                novice=(
                    "The screens are the other half of this desk. Three 4K screens "
                    "refreshing 120 times a second, with no compression, need about "
                    "96 gigabits a second. That is more than the cable's usual 80 in "
                    "one direction, so the link switches to Bandwidth Boost: 120 "
                    "gigabits a second towards the dock and 40 back. A backup to a "
                    "drive on one of the dock's Thunderbolt 5 sockets and the wired "
                    "network fit into what is left. At the busiest moment in the "
                    "trace the adapter supplies 314.5 of its 330 watts, and 18 of "
                    "those watts stay in the dock as heat."
                ),
                expert=(
                    "Three uncompressed 4K 120 Hz streams are about 96 Gb/s, so the "
                    "link runs Bandwidth Boost, 120 down and 40 up; a TB5 backup and "
                    "Ethernet fit in the remainder. Peak: 314.5 W of 330 W from the "
                    "adapter, 18 W kept by the dock."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="host-power", option_id="dell-300w", qty=1,
                        rationale="The laptop's demand is above the standard's 240 W ceiling; only the Dell rung covers it."),
            UseCaseItem(category_id="adapter", option_id="adapter-330w", qty=1,
                        rationale="280 W to the laptop, 16.5 W to ports and 18 W for the dock is 314.5 W: inside the adapter, with little to spare."),
            UseCaseItem(category_id="host-link", option_id="bandwidth-boost", qty=1,
                        rationale="Three 4K 120 Hz streams need about 96 Gb/s, more than the symmetric 80."),
            UseCaseItem(category_id="display-outputs", option_id="dp21", qty=2,
                        rationale="The first two monitors."),
            UseCaseItem(category_id="display-outputs", option_id="hdmi21", qty=1,
                        rationale="The third monitor."),
            UseCaseItem(category_id="tb-downstream", option_id="tb5-down", qty=1,
                        rationale="An NVMe drive for backups, reached through the PCIe tunnel."),
            UseCaseItem(category_id="network", option_id="gbe-25", qty=1,
                        rationale="Wired network for large transfers; small beside the displays."),
        ],
        outcomes=[
            Stat(label="Contract (Dell's figure)", value="Up to 300 W; volts and amps not published"),
            Stat(label="Adapter at the trace's peak", value="314.5 W of 330 W (illustrative)"),
            Stat(label="Link in use", value="109.8 of 120 Gb/s down, Bandwidth Boost on (illustrative)"),
            Stat(label="Cables to the laptop", value="1"),
        ],
    ),
    UseCase(
        id="mixed-fleet-hot-desk",
        title="A shared desk and whatever laptop sits down at it",
        summary=(
            "The same dock, the same cable, a different laptop each day. "
            "Each one gets the rung of the ladder it can ask for, and "
            "nobody configures anything."
        ),
        narrative=[
            L(
                standard=(
                    "A hot desk cannot know who is coming. On Monday it is a "
                    "Dell workstation, on Tuesday a thin laptop from another "
                    "maker that charges at 28 V, on Wednesday a visitor's older "
                    "machine with no Extended Power Range at all. The dock "
                    "offers all of them the same list, and each requests what "
                    "its own charging circuit accepts: up to 300 W, 140 W and "
                    "100 W respectively. The honest reading of Dell's two "
                    "headline numbers is exactly this. The 240 W figure for "
                    "non-Dell systems is not a penalty the dock applies; it is "
                    "the top of the USB standard, and many laptops stop lower."
                ),
                novice=(
                    "A hot desk is a shared desk that a different person uses each "
                    "day, so it cannot know which laptop is coming. On Monday it is a "
                    "Dell workstation. On Tuesday it is a thin laptop from another "
                    "maker that charges at 28 volts. On Wednesday it is a visitor's "
                    "older machine that does not support the higher-voltage charging "
                    "called Extended Power Range at all. The dock offers all three "
                    "the same list of power levels. Each asks for what its own "
                    "charging circuit can accept: up to 300 watts, 140 watts and 100 "
                    "watts. That is the fair way to read Dell's two headline numbers. "
                    "The 240-watt figure for non-Dell laptops is not a penalty the "
                    "dock imposes. It is the top of the USB standard, and many "
                    "laptops stop below it."
                ),
                expert=(
                    "Monday a Dell workstation, Tuesday a 28 V thin laptop, Wednesday "
                    "a non-EPR machine. Same offer list; each sink requests what it "
                    "accepts: up to 300 W, 140 W, 100 W. The 240 W non-Dell figure is "
                    "the USB ceiling, not a penalty, and many laptops stop lower."
                ),
            ),
            L(
                standard=(
                    "What a laptop does when its contract is smaller than its "
                    "demand is the laptop's business: it may charge slowly, "
                    "draw on its battery under load, or throttle. The twin's "
                    "contrast table puts a number on the gap for a 280 W "
                    "demand. Features follow the same rule as watts. MAC "
                    "address pass-through and Dock Power Button Sync need a "
                    "laptop that supports them; displays, USB and Ethernet "
                    "work for anyone."
                ),
                novice=(
                    "Sometimes a laptop needs more power than the level it agreed "
                    "with the dock. What happens then is up to the laptop. It may "
                    "charge slowly, it may use up its battery while working hard, or "
                    "it may slow itself down. The twin's comparison table puts a "
                    "number on the shortfall for a laptop that wants 280 watts. "
                    "Features follow the same rule as watts. Passing the laptop's "
                    "network address through the dock and using the dock's button as "
                    "the laptop's power button both need a laptop that supports them. "
                    "Screens, USB and the wired network work for anyone."
                ),
                expert=(
                    "A contract below demand is the laptop's problem: slow charge, "
                    "battery drain under load, or throttling. The contrast table "
                    "quantifies it for a 280 W demand. MAC pass-through and Power "
                    "Button Sync need laptop support; displays, USB and Ethernet do "
                    "not."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="host-power", option_id="epr-240w", qty=1,
                        rationale="The most a non-Dell laptop can be given: 48 V at 5 A."),
            UseCaseItem(category_id="host-power", option_id="epr-lower", qty=1,
                        rationale="Thin laptops with 28 V inputs land at 140 W on the same dock."),
            UseCaseItem(category_id="host-power", option_id="spr-100w", qty=1,
                        rationale="Older and smaller laptops stop at the Standard Power Range."),
            UseCaseItem(category_id="host-link", option_id="tb5-symmetric", qty=1,
                        rationale="Two displays fit in 80 Gb/s; older hosts link at their own lower speed."),
            UseCaseItem(category_id="display-outputs", option_id="dp21", qty=2,
                        rationale="Two monitors, the common shared-desk layout."),
            UseCaseItem(category_id="network", option_id="mac-pass-through", qty=1,
                        rationale="On laptops that support it, network access rules follow the person, not the desk."),
            UseCaseItem(category_id="usb-ports", option_id="usb-a", qty=4,
                        rationale="Keyboard, mouse receiver, webcam, headset: left plugged in for whoever arrives."),
        ],
        outcomes=[
            Stat(label="Dell laptop (Dell's figure)", value="Up to 300 W"),
            Stat(label="48 V EPR laptop (Dell's figure; the standard's ceiling)", value="Up to 240 W"),
            Stat(label="28 V EPR laptop (USB PD 3.1)", value="140 W"),
            Stat(label="Laptop without EPR (USB PD)", value="100 W"),
            Stat(label="Shortfall on a 280 W demand at 240 W", value="40 W, covered by the laptop's battery or by slowing down"),
        ],
    ),
    UseCase(
        id="fleet-managed-remotely",
        title="Two thousand docks nobody wants to visit",
        summary=(
            "An IT team that must keep dock firmware current and ports "
            "locked down across several buildings, including desks that "
            "sit empty for days."
        ),
        narrative=[
            L(
                standard=(
                    "Dock firmware has traditionally been updated through "
                    "whichever laptop happens to be plugged in, which means an "
                    "empty desk never updates and a busy one updates in the "
                    "middle of somebody's meeting. A Smart Dock has its own "
                    "controller and Wi-Fi radio, and Dell states that it can be "
                    "configured, deployed and updated over Wi-Fi with no PC "
                    "connected. In the twin, the management block is lit on "
                    "the very first step, before any cable goes in."
                ),
                novice=(
                    "A dock's built-in software, its firmware, has usually been "
                    "updated through whichever laptop happens to be plugged in. That "
                    "means an empty desk never gets updated, and a busy one gets "
                    "updated in the middle of somebody's meeting. A Smart Dock has "
                    "its own small controller and its own Wi-Fi. Dell states that it "
                    "can be set up, rolled out and updated over Wi-Fi with no "
                    "computer connected. In the twin, the management block is lit on "
                    "the very first step, before any cable is plugged in."
                ),
                expert=(
                    "Firmware traditionally updates through the attached laptop, so "
                    "empty desks never update and busy ones update mid-meeting. A "
                    "Smart Dock has its own controller and Wi-Fi and updates with no "
                    "PC connected (Dell). The management block is lit on the first "
                    "step."
                ),
            ),
            L(
                standard=(
                    "The administrator works in the Dell Device Management "
                    "Console: a fleet summary, and a firmware policy per group "
                    "that holds docks at the latest version, at a minimum "
                    "version or at a pinned one, applied on check-in or at a "
                    "scheduled time (Dell's description). Port disablement "
                    "turns off what a site does not allow. The details of what "
                    "the dock reports, how often it checks in and how the "
                    "radio is enrolled on a corporate network are in Dell's "
                    "Administrator's Guide and are not modelled here."
                ),
                novice=(
                    "The administrator works in a website called the Dell Device "
                    "Management Console. It shows a summary of all the docks. For "
                    "each group of docks it holds a firmware rule: keep to the newest "
                    "version, stay at or above a chosen version, or stay on one fixed "
                    "version. The rule is applied when a dock next contacts the "
                    "console or at a set time, by Dell's description. A feature "
                    "called port disablement switches off any sockets a site does not "
                    "allow. Some details are in Dell's Administrator's Guide and are "
                    "not modelled here: what the dock reports, how often it makes "
                    "contact, and how its Wi-Fi is joined to a company network."
                ),
                expert=(
                    "Dell Device Management Console: fleet summary and a per-group "
                    "firmware policy (latest, minimum or pinned; at check-in or "
                    "scheduled, per Dell). Port disablement by policy. Reporting, "
                    "check-in cadence and radio enrolment are in the Administrator's "
                    "Guide and not modelled."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="management", option_id="device-management-console", qty=1,
                        rationale="One console for the whole fleet of docks, peripherals and monitors."),
            UseCaseItem(category_id="management", option_id="firmware-policy", qty=1,
                        rationale="Scheduled, over-the-air updates reach empty desks and avoid working hours."),
            UseCaseItem(category_id="management", option_id="port-disablement", qty=1,
                        rationale="Site policy on ports, set centrally."),
            UseCaseItem(category_id="network", option_id="wol-pxe", qty=1,
                        rationale="Docked laptops can be woken and re-imaged over the wired network."),
            UseCaseItem(category_id="security-mounting", option_id="kernel-dma", qty=1,
                        rationale="A PCIe tunnel on every desk is a memory-access path; the operating system should fence it."),
            UseCaseItem(category_id="security-mounting", option_id="lock-slots", qty=1,
                        rationale="A dock on an open floor should stay on its desk."),
        ],
        outcomes=[
            Stat(label="PC needed to update a dock (Dell's claim)", value="None; over Wi-Fi"),
            Stat(label="Firmware policy choices (Dell)", value="Latest, minimum version, or specific version"),
            Stat(label="Dock draw with no laptop attached", value="About 4 W (illustrative)"),
        ],
    ),
]
