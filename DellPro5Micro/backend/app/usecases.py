"""Use-case build sheets for the Dell Pro 5 Micro twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three organisations are representative, not
named customers, and the counts and watts in the outcomes are illustrative
unless labelled as sourced."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="office-behind-the-monitor",
        title="Three hundred office desks with the computer behind the screen",
        summary=(
            "A general office refresh. The box hangs behind each monitor "
            "and takes power and picture over one cable, so the adapter on "
            "the floor is the monitor's."
        ),
        narrative=[
            L(
                standard=(
                    "An office wants desks with nothing on them but a screen, "
                    "a keyboard and a mouse. The Pro 5 Micro is fixed behind "
                    "each monitor, and the rear USB Type-C port takes power "
                    "from the monitor while sending it the picture. This is "
                    "the trace's idle step lived all day: about 12 W of a "
                    "budget that is rarely approached, with a blower that is "
                    "barely audible."
                ),
                novice=(
                    "An office wants desks with nothing on them except a screen, a "
                    "keyboard and a mouse. The Pro 5 Micro is fixed to the back of "
                    "each monitor. One cable runs from its rear USB Type-C port to "
                    "the monitor. The monitor sends power down that cable, and the "
                    "computer sends the picture back up it. All day, this is the "
                    "idle step of the trace. The machine draws about 12 W, far "
                    "below a budget it rarely comes near, and its blower can "
                    "barely be heard."
                ),
                expert=(
                    "Box behind each monitor, power in and picture out over the "
                    "rear Type-C. The trace's idle step all day: about 12 W "
                    "against a rarely approached budget, blower barely audible."
                ),
            ),
            L(
                standard=(
                    "The arithmetic to check before buying is the budget. "
                    "With power arriving from a monitor, the rating that "
                    "matters is the monitor's USB Power Delivery output, and "
                    "the ledger in this twin still has to fit under it: "
                    "processor, memory, drives, fan, and whatever people plug "
                    "into the USB ports. For office work on the 8-core "
                    "processor that is comfortable. What Dell's firmware does "
                    "on a supply smaller than 90 W is not published, so a "
                    "pilot on the chosen monitor is the honest test."
                ),
                novice=(
                    "The sum to check before buying is the power budget. When "
                    "power comes from a monitor, the figure that matters is how "
                    "many watts the monitor can supply over USB (its USB Power "
                    "Delivery output). Everything in this twin's ledger still has "
                    "to fit under that figure: the processor, the memory, the "
                    "drives, the fan, and whatever people plug into the USB ports. "
                    "For office work on the 8-core processor there is comfortable "
                    "room. Dell has not published what the machine's firmware does "
                    "when the supply is smaller than 90 W. The honest test is to "
                    "try a few machines on the chosen monitor first."
                ),
                expert=(
                    "Check the budget: on monitor power the limit is the monitor's "
                    "USB PD output, and the whole ledger (processor, memory, "
                    "drives, fan, USB loads) must fit under it. Comfortable for "
                    "office work on the 8-core part. Firmware behaviour below 90 W "
                    "is unpublished, so pilot on the chosen monitor."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="ultra-5-335", qty=300,
                        rationale="Office work spends its day near idle; the smaller processor leaves the most headroom."),
            UseCaseItem(category_id="memory", option_id="mem-16gb", qty=300,
                        rationale="Enough now, and the second look in three years is a module swap, not a new machine."),
            UseCaseItem(category_id="storage", option_id="ssd-512-qlc", qty=300,
                        rationale="Documents live on file shares; the local drive holds the system and a cache."),
            UseCaseItem(category_id="power", option_id="power-from-display", qty=300,
                        rationale="One cable per desk. The budget becomes the monitor's power output."),
            UseCaseItem(category_id="mounting", option_id="monitor-mount", qty=300,
                        rationale="A 1.17-litre box with no internal supply is light enough to hang."),
            UseCaseItem(category_id="management", option_id="vpro-amt", qty=300,
                        rationale="Three hundred machines behind three hundred monitors are patched and repaired without unbolting any."),
            UseCaseItem(category_id="operating-system", option_id="windows-11-pro", qty=300,
                        rationale="The standard corporate image."),
        ],
        outcomes=[
            Stat(label="Cables to each desk's computer", value="One, carrying power and display"),
            Stat(label="Power supplies inside the box", value="0"),
            Stat(label="Typical draw at an idle desktop", value="About 12 W (illustrative)"),
        ],
    ),
    UseCase(
        id="developer-keeps-it-local",
        title="A developer whose builds and models stay on the desk",
        summary=(
            "The heaviest work the machine is offered for: long all-core "
            "builds and local AI inference, with the data kept on the "
            "machine's own drives."
        ),
        narrative=[
            L(
                standard=(
                    "A developer compiles large projects and runs small "
                    "language models locally, on code that is not to leave "
                    "the building. This is the trace's burst and sustained "
                    "steps, repeated all day. The first seconds of a build "
                    "run at the opening pace; a build long enough to heat the "
                    "heatsink through settles at about 95% of it, the figure "
                    "StorageReview measured over 30 minutes. That is the "
                    "ceiling stated plainly, and for most builds it is a "
                    "small one."
                ),
                novice=(
                    "A developer compiles large software projects and runs small "
                    "language models on the machine, working on code that must not "
                    "leave the building. The day is the burst and sustained steps "
                    "of the trace, over and over. For its first seconds a build "
                    "runs at full pace. A build that goes on long enough to heat "
                    "the heatsink right through settles at about 95% of that pace, "
                    "the figure StorageReview measured over 30 minutes. That is "
                    "the ceiling, stated plainly. For most builds it is a small "
                    "loss."
                ),
                expert=(
                    "Large builds and small local language models on code that "
                    "stays in the building: the trace's burst and sustained steps "
                    "on repeat. Long builds settle at about 95% of the opening "
                    "pace (StorageReview, 30 minutes). A small ceiling for most "
                    "builds."
                ),
            ),
            L(
                standard=(
                    "The limits to weigh are the ones the drawing shows. "
                    "There is no card slot, so there is no discrete graphics "
                    "processor: models run on the 16 processor cores, the "
                    "integrated graphics and the 50 TOPS neural processing "
                    "unit, within 64 GB of memory. Work that needs a graphics "
                    "card belongs on a tower such as the one in the "
                    "DellProMaxTowerT2 twin, where the internal supply is "
                    "sized for the card. And where the DellThinClient twin "
                    "keeps nothing on the desk, this machine keeps "
                    "everything, so the self-encrypting drive and the lock "
                    "slot are part of the build."
                ),
                novice=(
                    "The limits to weigh are the ones the drawing shows. There is "
                    "no slot for an add-in card, so there can be no separate "
                    "graphics card. AI models run on what the processor has: its "
                    "16 cores, its built-in graphics and its neural processing "
                    "unit rated at 50 TOPS, with at most 64 GB of memory. Work "
                    "that needs a graphics card belongs on a tower, such as the "
                    "one in the DellProMaxTowerT2 twin, whose internal power "
                    "supply is sized for the card. There is also the question of "
                    "where the data lives. The DellThinClient twin keeps nothing "
                    "on the desk. This machine keeps everything. So the "
                    "self-encrypting drive and the lock slot are part of the build."
                ),
                expert=(
                    "No card slot, so no discrete GPU: models run on 16 cores, the "
                    "iGPU and the 50 TOPS NPU within 64 GB. GPU work belongs on a "
                    "tower (DellProMaxTowerT2), with a supply sized for the card. "
                    "Unlike the DellThinClient twin, everything is stored locally, "
                    "so the SED and lock slot are part of the build."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="ultra-7-366h", qty=1,
                        rationale="Sixteen cores for parallel builds; the processor the trace is drawn on."),
            UseCaseItem(category_id="memory", option_id="mem-64gb", qty=1,
                        rationale="Memory decides which local models and how many containers fit."),
            UseCaseItem(category_id="storage", option_id="ssd-1tb-sed", qty=1,
                        rationale="The source is on this drive, so the drive encrypts itself."),
            UseCaseItem(category_id="storage", option_id="ssd-second", qty=1,
                        rationale="Build output and model files on a second drive."),
            UseCaseItem(category_id="power", option_id="adapter-100w-usbc", qty=1,
                        rationale="Ten more watts of headroom for the hours spent near the peak with drives attached."),
            UseCaseItem(category_id="cooling", option_id="heatsink-blower", qty=1,
                        rationale="Not a choice, but the line that explains the 95%."),
            UseCaseItem(category_id="management", option_id="tpm-and-locks", qty=1,
                        rationale="Local data needs keys in hardware and a box that stays put."),
            UseCaseItem(category_id="operating-system", option_id="ubuntu-or-none", qty=1,
                        rationale="A Linux toolchain."),
        ],
        outcomes=[
            Stat(label="Sustained all-core pace", value="About 95% of the first pass (StorageReview)"),
            Stat(label="Peak draw in this twin's trace", value="85 W of 90 W (illustrative)"),
            Stat(label="Discrete graphics", value="None, and no slot for any"),
        ],
    ),
    UseCase(
        id="counter-with-old-peripherals",
        title="A service counter with a till drawer, a scanner and a receipt printer",
        summary=(
            "A branch counter where the computer is hidden, the "
            "peripherals are old, and several of them take their power "
            "from its ports."
        ),
        narrative=[
            L(
                standard=(
                    "A bank branch or a parts counter has equipment that "
                    "outlives computers: a serial till drawer, a barcode "
                    "scanner, a receipt printer, a signature pad. The option "
                    "bay takes a serial module for the first, and the USB "
                    "ports power the rest. This is the trace's ports-loaded "
                    "step. Every bus-powered device is a line in the same "
                    "ledger as the processor, and the engine's sum is what "
                    "says whether the adapter covers them."
                ),
                novice=(
                    "A bank branch or a parts counter has equipment that lasts "
                    "longer than computers do: a till drawer with an old-style "
                    "serial plug, a barcode scanner, a receipt printer, a pad for "
                    "signatures. The option bay takes a serial module for the till "
                    "drawer. The USB ports supply power to the rest. This is the "
                    "ports-loaded step of the trace. Every device that takes its "
                    "power from a USB port is a line in the same ledger as the "
                    "processor, and the engine's sum is what shows whether the "
                    "adapter can cover them all."
                ),
                expert=(
                    "Long-lived peripherals: a serial till drawer (serial module "
                    "in the option bay) and USB-powered scanner, printer and "
                    "signature pad. The trace's ports-loaded step: each "
                    "bus-powered device is a ledger line beside the processor, and "
                    "the engine's sum says whether the adapter covers them."
                ),
            ),
            L(
                standard=(
                    "A counter machine does light work, so the ledger has "
                    "room: the processor column that reads 52 W in the trace "
                    "is a few watts here, and 15 W of peripherals is a small "
                    "part of 90. The box sits on its stand under the counter, "
                    "locked down, and nobody on site maintains it. Intel "
                    "vPro's remote management reaches it over the wired "
                    "network when it will not start, which is why that part "
                    "of the map stays lit on standby power. The DellNativeEdge "
                    "twin covers managing a whole estate of unattended "
                    "machines like this one."
                ),
                novice=(
                    "A machine on a counter does light work, so its ledger has "
                    "room. The processor, which is shown at 52 W in the trace, "
                    "uses only a few watts here, and 15 W of plugged-in devices is "
                    "a small part of 90. The box stands on its stand under the "
                    "counter, locked down, and nobody at the branch looks after "
                    "it. When it will not start, Intel vPro's remote management "
                    "reaches it over the wired network. That is why that part of "
                    "the map stays lit on standby power. The DellNativeEdge twin "
                    "covers the management of a whole estate of unattended "
                    "machines like this one."
                ),
                expert=(
                    "Light duty leaves room: the processor column, 52 W in the "
                    "trace, is a few watts here, and 15 W of peripherals is little "
                    "of 90. Stand-mounted under the counter, locked, unattended; "
                    "vPro reaches it over wired Ethernet when it will not start, "
                    "hence the standby-lit management block. See DellNativeEdge "
                    "for fleet management."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="ultra-5-335", qty=1,
                        rationale="Counter software is light; the budget goes to the peripherals."),
            UseCaseItem(category_id="memory", option_id="mem-16gb", qty=1,
                        rationale="Sufficient for a line-of-business application and a browser."),
            UseCaseItem(category_id="storage", option_id="ssd-512-qlc", qty=1,
                        rationale="Transactions are stored centrally; the drive holds the system."),
            UseCaseItem(category_id="power", option_id="adapter-90w-barrel", qty=1,
                        rationale="The shipped adapter. Its rating covers the box and its bus-powered devices together."),
            UseCaseItem(category_id="option-module", option_id="module-serial", qty=1,
                        rationale="The till drawer speaks RS-232 and will for another decade."),
            UseCaseItem(category_id="ports", option_id="rear-ports", qty=1,
                        rationale="Scanner, printer and signature pad on the rear, out of the customer's reach."),
            UseCaseItem(category_id="mounting", option_id="vertical-stand", qty=1,
                        rationale="On edge under the counter, with the vents clear."),
            UseCaseItem(category_id="management", option_id="vpro-amt", qty=1,
                        rationale="No IT staff on site; the machine is repaired over the wire."),
            UseCaseItem(category_id="management", option_id="tpm-and-locks", qty=1,
                        rationale="A public space: the box is cabled to the furniture."),
        ],
        outcomes=[
            Stat(label="Who pays for the peripherals' power", value="The same 90 W adapter"),
            Stat(label="Over-budget watts", value="0, by the ledger's sum"),
            Stat(label="Site visits to fix a machine that will not boot", value="Fewer: vPro reaches it with the operating system down"),
        ],
    ),
]
