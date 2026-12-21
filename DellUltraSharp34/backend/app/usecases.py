"""Three desks this monitor could sit on."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="two-monitors-one-cable",
        title="Two monitors from a Thunderbolt laptop",
        summary="Both at 120 Hz on one cable, with the Optimized setting. The hub's USB is what slows under load.",
        narrative=[
            L(
                standard="The laptop plugs into the first monitor and the second plugs into the first with a Thunderbolt 4 cable. Dell's guide lists both at 3440 x 1440, 120 Hz, once Thunderbolt Daisy Chain is set to Optimized in the menu.",
                novice="The laptop plugs into the first screen and the second screen plugs into the first, using a Thunderbolt cable. Dell's guide says both run at full speed once a menu setting called Thunderbolt Daisy Chain is changed to Optimized.",
                expert="TBT host, TBT cable, Optimized: 120/120 (guide).",
            ),
            L(
                standard="On the twin's arithmetic the two pictures reserve 34.56 of the cable's 40 Gb/s. A large copy from a USB drive on the monitor runs at under a third of its speed while both panels are lit. Plug a fast drive into the laptop for a big copy.",
                novice="By this page's sums the two pictures take 34.56 of the cable's 40. That leaves little for the USB sockets, so copying a lot of files from a drive plugged into the screen is slow while both screens are on. For a big copy, plug the drive straight into the laptop.",
                expert="34.56 of 40 Gb/s reserved; USB bulk 2.94 Gb/s beside 2.5GbE.",
            ),
        ],
        config=[
            UseCaseItem(category_id="chain", option_id="tbt-chain", qty=1, rationale="The only chain Dell lists at 120 Hz on both."),
            UseCaseItem(category_id="panel", option_id="native", qty=2, rationale="Two pictures at 8 bits per colour."),
            UseCaseItem(category_id="hub", option_id="ethernet", qty=1, rationale="Wired network through the monitor."),
        ],
        outcomes=[Stat(label="Cables on the laptop", value="1"), Stat(label="Left for the hub", value="5.44 Gb/s at most")],
    ),
    UseCase(
        id="one-monitor-and-a-hub",
        title="One monitor as the desk's dock",
        summary="One picture leaves 22.72 Gb/s, so a 10 Gb/s copy and the network both run at full speed.",
        narrative=[
            L(
                standard="With one monitor the picture reserves 17.28 Gb/s. A USB copy at 10 Gb/s and 2.5GbE together ask for 12.5 and get it. The laptop charges at up to 90 W from the same cable.",
                novice="With one screen, the picture takes 17.28 of the cable's 40. A drive copying files and a busy network want 12.5 together and get all of it. The same cable charges the laptop with up to 90 watts.",
                expert="17.28 reserved; 12.5 Gb/s of hub load delivered; PD 90 W.",
            ),
            L(
                standard="Split in two with the internal MST mode, the one panel gives the laptop two 1720 x 1440 displays. Dell does not publish their timings.",
                novice="The screen can also be set to behave like two screens side by side, each 1,720 dots wide, for laptops that arrange windows better across two screens.",
                expert="iMST: 2 x 1720 x 1440, timings unpublished.",
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="native", qty=1, rationale="One picture at 120 Hz."),
            UseCaseItem(category_id="hub", option_id="usb", qty=1, rationale="Drives and input devices on the monitor."),
            UseCaseItem(category_id="power", option_id="laptop-power", qty=1, rationale="No separate charger."),
        ],
        outcomes=[Stat(label="Left for the hub", value="22.72 Gb/s at most"), Stat(label="To the laptop", value="up to 90 W")],
    ),
    UseCase(
        id="usb-c-laptop",
        title="A USB-C laptop without Thunderbolt",
        summary="The first monitor works at 120 Hz. Dell lists a second in the chain as not supported.",
        narrative=[
            L(
                standard="Dell's guide lists a USB-C host at 3440 x 1440, 120 Hz on the first monitor and gives 'Not supported' for the second, over either cable. The product page says the same: daisy chaining on a single cable requires Thunderbolt.",
                novice="A laptop whose USB-C socket is not Thunderbolt runs the first screen at full speed. Dell's guide says a second screen plugged into the first is not supported. Dell's product page says the same thing.",
                expert="USB-C (MFDP) host: primary 120 Hz, secondary not supported.",
            ),
            L(
                standard="A second monitor on such a laptop needs its own cable to the laptop, or a dock. Check the port for the Thunderbolt mark before buying two.",
                novice="To use two screens with that laptop, the second needs its own cable to the laptop or a separate dock. Look for the small lightning mark beside the socket before buying two screens.",
                expert="Second sink needs its own source port.",
            ),
        ],
        config=[
            UseCaseItem(category_id="chain", option_id="usbc-host", qty=1, rationale="What Dell's guide lists for this host."),
            UseCaseItem(category_id="panel", option_id="native", qty=1, rationale="One picture at 120 Hz."),
        ],
        outcomes=[Stat(label="First monitor", value="3440 x 1440, 120 Hz"), Stat(label="Second monitor in the chain", value="not supported")],
    ),
]
