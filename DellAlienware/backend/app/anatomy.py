"""Interior-anatomy data: annotated floorplans of Alienware 18-inch laptops.

Like the GPU and R760 apps, the anatomy is data, not code. Each ``Anatomy``
describes the laptop opened from below — bottom cover off, battery and
motherboard exposed — as regions in a normalized 100×62 coordinate space
the frontend renders as SVG. Rear (hinge) edge is at y=0; the palm-rest
edge at y=62. Dual fans sit in the top corners, the motherboard with the
CPU and GPU dies spans the center, and the battery fills the bottom third.

Geometry is stylized, traced from Dell's service photo of the m18 interior
(frontend/public/alienware-interior.jpg). Per the project's scope
guardrails: favor a correct mental model over exact mm placement.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Anatomy, Photo, PhotoHotspot, Region, SourceLink, Stat


def _box(region_id: str, x0: float, y0: float, x1: float, y1: float) -> PhotoHotspot:
    """A rectangular hotspot, corners in 0-1 photo coordinates."""
    return PhotoHotspot(region_id=region_id,
                        points=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


# Hotspots on the service photo, traced by eye with
# tools/hotspot_editor.html. Not located, so not outlined: the heat-pipe
# assembly (lifted off in this photo; only its fin stacks remain at the
# vents), the DC-in jack, the charger circuit, the SO-DIMM and M.2 slots (on
# the other face of the board) and the Wi-Fi card.
_INTERIOR_HOTSPOTS = [
    PhotoHotspot(region_id="fan-left", points=[
        (0.080, 0.215), (0.287, 0.215), (0.287, 0.360), (0.265, 0.420),
        (0.215, 0.465), (0.150, 0.470), (0.105, 0.440), (0.080, 0.380),
    ]),
    PhotoHotspot(region_id="fan-right", points=[
        (0.725, 0.225), (0.922, 0.225), (0.925, 0.380), (0.900, 0.435),
        (0.850, 0.470), (0.790, 0.465), (0.745, 0.420), (0.725, 0.360),
    ]),
    _box("cpu", 0.308, 0.245, 0.490, 0.392),
    _box("gpu", 0.542, 0.256, 0.616, 0.390),
    _box("vram", 0.533, 0.153, 0.620, 0.220),
    _box("ec", 0.810, 0.513, 0.857, 0.572),
    _box("io-left", 0.026, 0.260, 0.068, 0.500),
    _box("io-right", 0.944, 0.230, 0.986, 0.476),
    _box("battery", 0.078, 0.632, 0.938, 0.878),
]

_INTERIOR_SHOWS = (
    "the pack is labelled 92 Wh and the board is dated 2014. The "
    "heat-pipe assembly has been lifted off, so the CPU (left) and the GPU "
    "beside it sit bare between the two fans, and the red box and the word "
    "Battery are printed on the photo."
)

P_M18_INTERIOR = Photo(
    url="/alienware-interior.jpg",
    caption=(
        "A Dell service photo of an Alienware laptop with the bottom cover "
        "off. It is an older machine than the m18: " + _INTERIOR_SHOWS + " "
        "The layout is the one the m18 keeps: a fan in each rear corner, the "
        "mainboard between them, and the battery across the front third."
    ),
    credit="Dell Alienware service photo",
    hotspots=_INTERIOR_HOTSPOTS,
)

_FAN_DESC = (
    L(
        standard=(
            "One of the two main fans. High-blade-count blowers pull air through "
            "the bottom intake, push it across the fin stacks at the heat-pipe "
            "ends, and exhaust it out the rear and sides. Fan curves follow the "
            "AWCC (Alienware Command Center) thermal mode — from 'Quiet' up to "
            "'Full Speed', which pins them at 100%. The brief full-speed blip at "
            "power-on is a documented self-test, not a fault."
        ),
        novice=(
            "One of the laptop's two main fans. Each has many small "
            "blades. It draws cool air in through openings in the "
            "underside, pushes it across a stack of thin metal fins "
            "where the heat from the chips ends up, and blows the "
            "warmed air out of the back and sides. How fast the fans "
            "spin follows the cooling setting you choose in Alienware "
            "Command Center (AWCC), Dell's control program. The "
            "settings run from \"Quiet\" up to \"Full Speed\", which "
            "holds the fans at 100% all the time. When you switch the "
            "laptop on, the fans race to full speed for a moment. "
            "Dell documents that as a self-test. It is not a fault."
        ),
        expert=(
            "High-blade-count blower: bottom intake, across the fin "
            "stacks at the heat-pipe ends, out the rear and sides. "
            "Curves follow the AWCC thermal mode, 'Quiet' through "
            "'Full Speed' (pinned at 100%). The power-on full-speed "
            "blip is a documented self-test."
        ),
    )
)

_IO_DESC = (
    L(
        standard=(
            "A side port cluster: USB-A, USB-C, and audio on the chassis edge, "
            "wired back to the motherboard. Bus-powered peripherals hanging off "
            "these ports count against the same adapter power budget as the CPU "
            "and GPU — Dell's hybrid-power KB calls out 'gaming with USB devices "
            "attached' as a load that can push total demand past the adapter."
        ),
        novice=(
            "A group of sockets on the side of the laptop: the older "
            "rectangular USB-A, the newer oval USB-C, and audio. They "
            "are wired back to the main circuit board. Anything you "
            "plug in that takes its power from the socket, such as an "
            "external drive, draws on the same supply of adapter "
            "power that the processor and graphics chip are sharing. "
            "Dell's support article on hybrid power names \"gaming "
            "with USB devices attached\" as a load that can push the "
            "total above what the adapter can supply."
        ),
        expert=(
            "Side port cluster: USB-A, USB-C, audio. Bus-powered "
            "peripherals count against the same adapter budget as CPU "
            "and GPU; Dell's hybrid-power KB cites 'gaming with USB "
            "devices attached' as a load that can exceed the adapter."
        ),
    )
)


def _regions_18_inch(vram: str = "GDDR6") -> list[Region]:
    """The shared 18-inch floorplan; both dies use the same physical layout.

    Region ids are the vocabulary ``PowerState.activeRegions`` speaks, so
    the set (and ids) must stay in sync with engine.py. ``vram`` is the one
    thing that differs on the board: GDDR6 on the RTX 40-series m18 R2,
    GDDR7 on the RTX 50-series 18 Area-51 (both per Dell's owner's manuals).
    """
    return [
        Region(
            id="fan-left",
            kind="cooling",
            label="Fan · left",
            x=2, y=2, w=16, h=14,
            description=_FAN_DESC,
        ),
        Region(
            id="fan-right",
            kind="cooling",
            label="Fan · right",
            x=82, y=2, w=16, h=14,
            description=_FAN_DESC,
        ),
        Region(
            id="heatpipes",
            kind="cooling",
            label="Vapor chamber · heat pipes",
            x=20, y=4, w=42, h=6,
            description=(
                L(
                    standard=(
                        "The copper thermal assembly bridging the CPU and GPU dies "
                        "to both fans' fin stacks. On this class of machine it "
                        "combines heat pipes with a vapor chamber — "
                        + term("vapor chamber", "a flat, sealed plate in which a working fluid evaporates over the die and condenses at the cool end, spreading heat far faster than solid copper")
                        + ". Dell brands the stack 'Cryo-tech'; on the highest trims "
                        "a gallium-based liquid-metal compound (Element 31) "
                        "replaces conventional paste on the CPU die."
                    ),
                    novice=(
                        "The copper part that carries heat away from the two "
                        "hottest chips, the processor and the graphics chip, to "
                        "the fins in front of both fans. It combines two things. "
                        "Heat pipes are sealed copper tubes. A vapor chamber is a "
                        "flat sealed plate with a little liquid inside. The "
                        "liquid boils where the plate touches the hot chip, "
                        "travels as vapor to the cooler end, and turns back into "
                        "liquid there, giving up its heat. That moves heat far "
                        "faster than a solid piece of copper could. Dell's name "
                        "for the whole assembly is \"Cryo-tech\". On the most "
                        "expensive versions the usual paste between the processor "
                        "and the plate is replaced with a liquid metal based on "
                        "gallium, which Dell calls Element 31."
                    ),
                    expert=(
                        "Copper assembly bridging CPU and GPU dies to both fin "
                        "stacks: heat pipes plus a vapor chamber. Branded "
                        "'Cryo-tech'; top trims use a gallium-based liquid metal "
                        "(Element 31) on the CPU die."
                    ),
                )
            ),
        ),
        Region(
            id="dc-in",
            kind="power",
            label="DC-in jack",
            x=74, y=2, w=6, h=5,
            description=(
                L(
                    standard=(
                        "The rear power jack: a 7.4 mm outer / 5.1 mm inner coaxial "
                        "barrel carrying 19.5 V DC, plus a third center pin that is "
                        "a 1-Wire data line. Over that pin the laptop reads the "
                        "adapter's PSID (power supply ID) EEPROM to learn its "
                        "wattage before trusting it — a bent center pin is the "
                        "classic cause of BIOS reporting the adapter as 'Unknown'."
                    ),
                    novice=(
                        "The socket on the back where the power adapter plugs in. "
                        "The plug is a round barrel 7.4 mm across on the outside "
                        "and 5.1 mm on the inside, and it brings in 19.5 volts of "
                        "direct current. In the middle of the socket is a third "
                        "contact, a thin pin, which carries data and not power. "
                        "Through that pin the laptop reads "
                        + term("PSID", "a small memory chip inside the adapter")
                        + ", the PSID or power supply ID, to find out how many watts "
                        "the adapter can supply. It does this before it relies on "
                        "the adapter for anything. If the pin gets bent, the read "
                        "fails, and the laptop's setup screen (BIOS) lists the "
                        "adapter as \"Unknown\". That is the classic cause of that "
                        "message."
                    ),
                    expert=(
                        "7.4 mm / 5.1 mm coaxial barrel at 19.5 V DC plus a "
                        "centre-pin 1-Wire line to the adapter's PSID EEPROM, "
                        "read for wattage before the adapter is trusted. A bent "
                        "centre pin is the classic cause of an 'Unknown' adapter "
                        "in BIOS."
                    ),
                )
            ),
        ),
        Region(
            id="cpu",
            kind="board",
            label="CPU",
            x=26, y=12, w=14, h=10,
            description=(
                L(
                    standard=(
                        "The processor die, soldered to the motherboard under the "
                        "thermal assembly. It can burst far above its sustained "
                        "power, and package temperatures touching 99–100 °C under "
                        "load are documented as normal: Intel's thermal control "
                        "circuit trims a few hundred MHz at the limit rather than "
                        "shutting down. A 'TCC offset' slider in Alienware Command "
                        "Center can move that trigger up to 15 °C lower for a "
                        "cooler, slightly slower machine."
                    ),
                    novice=(
                        "The processor, the chip that runs the programs. It is "
                        "soldered to the main circuit board and sits under the "
                        "cooling assembly. For short periods it can use far more "
                        "power than it can keep up for long. Under heavy work its "
                        "temperature will touch 99 to 100 °C, and Dell documents "
                        "that as normal. A protective circuit made by Intel, the "
                        "chip's maker, slows the processor by a few hundred "
                        "megahertz when it reaches the limit. It does not switch "
                        "the laptop off. In Alienware Command Center there is a "
                        "slider called \"TCC offset\" that lowers the temperature "
                        "at which this slowing begins, by up to 15 °C. The result "
                        "is a cooler machine that is slightly slower."
                    ),
                    expert=(
                        "Soldered under the thermal assembly. Bursts far above "
                        "sustained power; 99–100 °C package temperatures are "
                        "documented as normal, with Intel's TCC trimming a few "
                        "hundred MHz at the limit. The AWCC 'TCC offset' lowers "
                        "the trigger by up to 15 °C."
                    ),
                )
            ),
        ),
        Region(
            id="gpu",
            kind="board",
            label="GPU die",
            x=48, y=12, w=16, h=12,
            description=(
                L(
                    standard=(
                        "The discrete GPU, soldered alongside the CPU and sharing "
                        "the same thermal assembly. Its power budget is the TGP "
                        "(total graphics power) — the sustained wattage the "
                        "platform lets it draw, 175 W here, which the GPU only "
                        "gets on AC with a recognized full-wattage adapter. On "
                        "battery or an 'Unknown' adapter the platform cuts this "
                        "limit sharply."
                    ),
                    novice=(
                        "The graphics chip, which draws the picture in games and "
                        "also does heavy calculation. It is a separate chip from "
                        "the processor, soldered next to it and cooled by the "
                        "same assembly. The amount of power it is allowed is "
                        "called TGP, total graphics power. That is the number of "
                        "watts the laptop lets it draw continuously, and here it "
                        "is 175. The chip only gets that full allowance when the "
                        "laptop is on mains power through an adapter it has "
                        "recognized and that is large enough. On battery, or on "
                        "an adapter the laptop lists as \"Unknown\", the allowance "
                        "is cut sharply."
                    ),
                    expert=(
                        "Discrete GPU soldered beside the CPU on the shared "
                        "thermal assembly. TGP is 175 W, granted only on AC with "
                        "a recognized full-wattage adapter; on battery or an "
                        "'Unknown' adapter the platform cuts the limit sharply."
                    ),
                )
            ),
        ),
        Region(
            id="vram",
            kind="memory",
            label=f"{vram} VRAM",
            x=48, y=25, w=16, h=4,
            description=(
                L(
                    standard=(
                        f"The GPU's dedicated graphics memory: {vram} packages "
                        "arranged around the GPU die to keep trace lengths short. "
                        "They share the GPU's thermal solution via pads to the "
                        "vapor-chamber plate, and their power draw is accounted "
                        "inside the GPU's TGP budget."
                    ),
                    novice=(
                        f"The graphics chip's own memory, called VRAM. It is made of {vram} "
                        "memory chips placed close around the graphics chip so that the "
                        "wiring between them stays short. They have no cooler of their own. "
                        "Soft heat-conducting pads press them against the same vapor-chamber "
                        "plate that cools the graphics chip. The power they use is counted "
                        "inside the graphics chip's allowance, the TGP (total graphics "
                        "power), and is not an extra on top of it."
                    ),
                    expert=(
                        f"{vram} packages around the GPU die for short traces, padded to the "
                        "vapor-chamber plate. Their draw is inside the GPU's TGP budget."
                    ),
                )
            ),
        ),
        Region(
            id="ec",
            kind="board",
            label="Embedded controller",
            x=20, y=24, w=8, h=6,
            description=(
                L(
                    standard=(
                        "The EC (embedded controller): a small always-on "
                        "microcontroller that runs even when the laptop is 'off', "
                        "drawing a few watts from battery or standby power. It "
                        "owns the power button, the keyboard, the fans, the "
                        "adapter PSID handshake, and the power-budget decision — "
                        "the whole plug-in sequence in this simulator is the EC's "
                        "state machine."
                    ),
                    novice=(
                        "The embedded controller, or EC, is a tiny separate "
                        "computer on the main board. It never switches off. It "
                        "keeps running when the laptop looks \"off\", using a few "
                        "watts from the battery or from the adapter. It looks "
                        "after the power button, the keyboard and the fans. It "
                        "also reads the adapter's identity chip (the PSID) and "
                        "decides how much power each part of the laptop may have. "
                        "Everything that happens in this simulator when you plug "
                        "the adapter in is this one chip working through its list "
                        "of steps in order."
                    ),
                    expert=(
                        "Always-on microcontroller, a few watts from battery or "
                        "standby power. Owns the power button, keyboard, fans, "
                        "the PSID handshake and the power-budget decision; the "
                        "plug-in sequence in this simulator is the EC's state "
                        "machine."
                    ),
                )
            ),
        ),
        Region(
            id="charger",
            kind="power",
            label="Charger · power path",
            x=66, y=12, w=10, h=8,
            description=(
                L(
                    standard=(
                        "The charging and power-path stage near the DC-in jack: "
                        "the circuitry that decides whether the system runs from "
                        "the adapter, the battery, or both at once (hybrid power), "
                        "and that steps 19.5 V down to the pack's charge voltage "
                        "through the precharge, constant-current, and constant-"
                        "voltage stages of a Li-ion charge cycle."
                    ),
                    novice=(
                        "The circuitry next to the power socket that directs the "
                        "electricity. It decides, moment by moment, whether the "
                        "laptop runs from the adapter, from the battery, or from "
                        "both together, which Dell calls hybrid power. It also "
                        "charges the battery. To do that it lowers the adapter's "
                        "19.5 volts to the voltage the battery needs, and it "
                        "works through the stages every lithium-ion battery is "
                        "charged in: a gentle start called precharge, then a "
                        "steady current, then a steady voltage as the battery "
                        "fills."
                    ),
                    expert=(
                        "Power-path stage beside DC-in: selects adapter, battery "
                        "or both (hybrid power) and bucks 19.5 V to pack voltage "
                        "through precharge, CC and CV."
                    ),
                )
            ),
        ),
        Region(
            id="dimm",
            kind="memory",
            label="SO-DIMM slots",
            x=30, y=25, w=14, h=8,
            description=(
                L(
                    standard=(
                        "Two user-accessible SO-DIMM slots for DDR5 system memory "
                        "— one of the reasons the m-series chassis is thick where "
                        "thin-and-light designs solder RAM. Memory is checked "
                        "during POST; the power LED blinking a red/blue 2,3 code "
                        "means no memory was detected."
                    ),
                    novice=(
                        "Two sockets for the laptop's main memory, the DDR5 "
                        "modules that programs use while they run. The modules "
                        "are a small laptop size called SO-DIMM, and the owner "
                        "can reach and change them. That is one reason this kind "
                        "of laptop is thick. Thin, light laptops solder their "
                        "memory to the board, where it cannot be replaced. The "
                        "laptop tests its memory every time it starts, in a "
                        "routine called POST. If the power light blinks in red "
                        "and blue with the pattern Dell numbers 2,3, the test "
                        "found no memory at all."
                    ),
                    expert=(
                        "Two user-accessible DDR5 SO-DIMM slots, one reason the "
                        "chassis is thick. Checked during POST; a red/blue 2,3 "
                        "power-LED code means no memory detected."
                    ),
                )
            ),
        ),
        Region(
            id="ssd",
            kind="storage",
            label="M.2 SSD slots",
            x=66, y=22, w=10, h=8,
            description=(
                L(
                    standard=(
                        "M.2 slots for NVMe SSDs, under thermal pads that sink "
                        "into the chassis. The OS loads from here during boot; "
                        "sustained transfers add a handful of watts to the system "
                        "power the adapter budget must cover."
                    ),
                    novice=(
                        "Sockets for the laptop's storage drives. They take "
                        "solid-state drives in the small M.2 shape that use the "
                        "fast NVMe connection. Soft heat-conducting pads sit on "
                        "top and pass the drives' warmth into the laptop's body. "
                        "The operating system is read from here each time the "
                        "laptop starts. When a drive is busy copying for a long "
                        "time it uses a few extra watts, and those watts come out "
                        "of the same adapter supply as everything else."
                    ),
                    expert=(
                        "M.2 NVMe slots under thermal pads sinking into the "
                        "chassis. Boot device; sustained transfers add a handful "
                        "of watts to the adapter budget."
                    ),
                )
            ),
        ),
        Region(
            id="wlan",
            kind="wireless",
            label="Wi-Fi module",
            x=8, y=20, w=8, h=6,
            description=(
                L(
                    standard=(
                        "The M.2 2230 wireless module (Wi-Fi + Bluetooth), with "
                        "antenna leads running up into the display lid. A "
                        "single-digit-watt consumer, but one that stays powered "
                        "in modern-standby sleep states."
                    ),
                    novice=(
                        "The small card that provides Wi-Fi and Bluetooth. It is "
                        "the short M.2 2230 size, and thin antenna wires run from "
                        "it up into the lid behind the screen. It uses very "
                        "little power, fewer than ten watts. It matters to the "
                        "power story for one reason: it stays switched on while "
                        "the laptop is in its modern sleep state, known as modern "
                        "standby."
                    ),
                    expert=(
                        "M.2 2230 Wi-Fi + Bluetooth, antenna leads into the lid. "
                        "Single-digit watts, but powered through modern-standby "
                        "sleep states."
                    ),
                )
            ),
        ),
        Region(
            id="io-left",
            kind="io",
            label="I/O · left",
            x=0.5, y=18, w=5, h=24,
            description=_IO_DESC,
        ),
        Region(
            id="io-right",
            kind="io",
            label="I/O · right",
            x=94.5, y=18, w=5, h=24,
            description=_IO_DESC,
        ),
        Region(
            id="battery",
            kind="battery",
            label="Battery · 6-cell Li-ion",
            x=14, y=42, w=72, h=18,
            description=(
                L(
                    standard=(
                        "The 6-cell lithium-ion pack spanning the front of the "
                        "chassis, with its own battery management system. It is "
                        "not just a backup: under peak load the platform "
                        "deliberately discharges it in parallel with the AC "
                        "adapter (hybrid power), and its firmware enforces the "
                        "94–100% hold band, the precharge rules for a deeply "
                        "drained pack, and the under-voltage protection that "
                        "hard-stops everything if a weak adapter lets it run dry."
                    ),
                    novice=(
                        "The battery, a lithium-ion pack of six cells that runs "
                        "across the front of the laptop. It has its own small "
                        "control circuit, called a battery management system. The "
                        "battery is more than a reserve for when the mains is "
                        "unplugged. When the laptop is working at its hardest, it "
                        "deliberately draws on the battery and the adapter at the "
                        "same time, which Dell calls hybrid power. The battery's "
                        "own software also enforces three rules. Between 94% and "
                        "100% full it is held where it is and not topped up. A "
                        "battery that has been run very low is charged gently at "
                        "first. And if a weak adapter lets the battery run "
                        "completely flat, under-voltage protection cuts all power "
                        "to protect the cells."
                    ),
                    expert=(
                        "6-cell Li-ion pack with its own BMS. Discharged in "
                        "parallel with AC under peak load (hybrid power). "
                        "Firmware enforces the 94–100% hold band, precharge for a "
                        "deeply drained pack and UVP hard-stop if a weak adapter "
                        "runs it dry."
                    ),
                )
            ),
        ),
    ]


M18_R2_ANATOMY = Anatomy(
    id="m18-r2",
    name="Alienware m18 R2",
    vendor="Dell (Alienware)",
    platform="18″ gaming laptop · Intel HX + RTX 40-series",
    year=2024,
    width=100,
    height=62,
    overview=L(
        novice=(
            "This is the underside of a large gaming laptop with the base "
            "removed, and it is arranged here to show one thing: where the "
            "electricity goes. Power arrives at a socket on the rear right "
            "from the mains adapter. Next to it sits the circuitry that "
            "decides, moment to moment, how to split that power between "
            "running the machine and charging the battery — and a small "
            "always-on controller referees the whole arrangement. The "
            "processor and the graphics chip sit under a shared cooling "
            "assembly with two fans. The important detail is that those two "
            "chips together can want more power than the adapter can supply, "
            "which is why the battery is wired to help out rather than merely "
            "to be charged."
        ),
        plain=(
            "The m18 R2 opened from below, laid out as the power path made "
            "visible. 19.5 V enters at the DC-in jack on the rear right; the "
            "charger and power-path stage beside it routes energy between "
            "adapter, battery, and system; and the embedded controller on the "
            "motherboard referees the exchange. The CPU and GPU sit under a "
            "shared vapor-chamber and heat-pipe assembly between two fans. "
            "Together they can demand more than the 280 W adapter provides, "
            "which is exactly why the 97 Wh battery across the front third is "
            "wired to supplement the wall rather than only to replace it."
        ),
        standard=(
            "The m18 R2 opened from below. The layout is the power path made "
            "visible: 19.5 V enters at the DC-in jack (rear right), the "
            "charger and power-path stage beside it routes energy between "
            "adapter, battery, and system, and the EC on the motherboard "
            "referees the whole exchange. The CPU and GPU dies sit under a "
            "shared vapor-chamber-and-heat-pipe assembly flanked by two fans "
            "— together they can demand more than the 280 W adapter supplies, "
            "which is exactly why the 97 Wh battery across the front third is "
            "wired to supplement the wall, not just replace it."
        ),
        technical=(
            "m18 R2 bottom-up, arranged as the power path: 19.5 V at the "
            "DC-in jack (rear right), charger and power-path stage adjacent "
            "routing between adapter, battery, and system, EC arbitrating. "
            "CPU and GPU share a vapor-chamber and heat-pipe assembly between "
            "two fans; combined demand exceeds the 280 W adapter, so the 97 "
            "Wh pack is wired to supplement rather than only to charge."
        ),
        expert=(
            "m18 R2: 19.5 V DC-in, charger/power-path stage, EC arbitration. "
            "Shared CPU/GPU vapor chamber, dual fan. Combined demand > 280 W "
            "adapter, so the 97 Wh pack supplements — hybrid power, not just "
            "charge."
        ),
    ),
    regions=_regions_18_inch(),
    stats=[
        Stat(label="Adapter", value="280 W or 360 W SFF · 19.5 V barrel"),
        Stat(label="Adapter ID", value="1-Wire PSID chip, center pin"),
        Stat(label="Battery", value="6-cell 97 Wh · 11.4 V"),
        Stat(label="ExpressCharge", value="~80% in 1 h, powered off (Dell's rating)"),
        Stat(label="GPU power", value="RTX 4090 Laptop · 175 W TGP"),
        Stat(label="CPU", value="i9-14900HX · up to 157 W"),
        Stat(label="Hybrid power", value="Battery supplements AC at peak"),
    ],
    sources=[
        SourceLink(
            label="Dell — m18 R2 power adapter specs",
            url="https://www.dell.com/support/manuals/en-us/alienware-m18-r2-laptop/alienware-m18-r2-owners-manual/power-adapter?guid=guid-f26b1c4b-c8be-4a81-9936-781588327ef5&lang=en-us",
        ),
        SourceLink(
            label="Dell — m18 R2 battery specs (97 Wh, 11.4 V, charge times)",
            url="https://www.dell.com/support/manuals/en-us/alienware-m18-r2-laptop/alienware-m18-r2-owners-manual/battery?guid=guid-f65273b2-af5e-4c69-b895-7cef2148f79d&lang=en-us",
        ),
        SourceLink(
            label="Dell — ExpressCharge and ExpressCharge Boost ratings",
            url="https://www.dell.com/support/manuals/en-us/dell-wd19-130w-dock/wd19_userguide/dell-expresscharge-and-expresscharge-boost-overview?guid=guid-291d7a27-2ccb-4f0c-8c67-45869f58918d&lang=en-us",
        ),
        SourceLink(
            label="Dell KB — thermal modes, TCC offset, 99–100 °C as normal",
            url="https://www.dell.com/support/kbdoc/en-us/000198980/alienware-x15-r2-and-x17-r2-guide-to-thermal-controls-in-operating-modes-in-alienware-command-center",
        ),
        SourceLink(
            label="Dell KB — battery drain on AC is hybrid power by design",
            url="https://www.dell.com/support/kbdoc/en-us/000143915/alienware-15-r3-15-r4-17-r4-17-r5-m15-m17-performance-issue-or-battery-drain-while-ac-adapter-is-connected",
        ),
        SourceLink(
            label="Dell KB — wrong/unknown AC adapter on Alienware laptops",
            url="https://www.dell.com/support/kbdoc/en-us/000218837/no-power-after-shut-down-using-the-incorrect-ac-adapter-on-alienware-gaming-laptops",
        ),
        SourceLink(
            label="Dell — m18 R2 diagnostic LED codes",
            url="https://www.dell.com/support/manuals/en-us/alienware-m18-r2-laptop/alienware-m18-r2-owners-manual/system-diagnostic-lights",
        ),
    ],
    photo=P_M18_INTERIOR,
)

AREA51_18_ANATOMY = Anatomy(
    id="area51-18",
    name="Alienware 18 Area-51",
    vendor="Dell (Alienware)",
    platform="18″ gaming laptop · Core Ultra 200HX + RTX 50-series",
    year=2025,
    width=100,
    height=62,
    overview=L(
        novice=(
            "This is the newer version of the same machine, after Dell "
            "retired the old model names in 2025. Inside, very little has "
            "moved: the same two fans, the same shared cooling block over the "
            "processor and graphics chip, the same battery across the front, "
            "and the same power socket with the same handshake that lets the "
            "laptop check which adapter is plugged in. What changed is the "
            "chips themselves, which are newer and hungrier — the top "
            "graphics option alone can draw 175 W. That is the usual pattern "
            "in laptop design: the layout is durable and the silicon on top "
            "of it turns over every year or two."
        ),
        plain=(
            "The 18 Area-51 is the m18's successor from the 2025 rebrand that "
            "retired the m- and x-series names. The interior follows the same "
            "18-inch recipe — dual fans, a shared CPU and GPU thermal "
            "assembly now branded 'Cryo-chamber', battery across the front, "
            "19.5 V barrel input with the 1-Wire handshake that identifies "
            "the adapter — so this floorplan reuses the m18 layout as its "
            "mental model. What changed is the silicon on top of it: Core "
            "Ultra 200HX processors and RTX 50-series graphics up to a 175 W "
            "RTX 5090."
        ),
        standard=(
            "The 18 Area-51 is the m18's successor from the 2025 rebrand that "
            "retired the m-/x-series names. The interior follows the same "
            "18-inch recipe — dual fans, a shared CPU/GPU thermal assembly "
            "(now branded 'Cryo-chamber'), battery across the front, 19.5 V "
            "barrel input with the 1-Wire PSID handshake — so this floorplan "
            "reuses the m18 layout as its mental model. What changed is the "
            "silicon on top of it: Core Ultra 200HX and RTX 50-series GPUs up "
            "to a 175 W TGP RTX 5090."
        ),
        technical=(
            "Successor to the m18 after the 2025 rebrand. Same 18-inch recipe "
            "— dual fan, shared CPU/GPU thermal assembly ('Cryo-chamber'), "
            "front-mounted pack, 19.5 V barrel input with 1-Wire PSID "
            "handshake — so the floorplan is reused as the mental model. The "
            "change is silicon: Core Ultra 200HX and RTX 50-series to a 175 W "
            "TGP RTX 5090."
        ),
        expert=(
            "18 Area-51: m18 chassis recipe retained (dual fan, shared "
            "CPU/GPU vapor chamber, 19.5 V + 1-Wire PSID). Delta is silicon — "
            "Core Ultra 200HX, RTX 50-series to 175 W TGP."
        ),
    ),
    regions=_regions_18_inch(vram="GDDR7"),
    stats=[
        Stat(label="Adapter", value="280 W or 360 W · 19.5 V barrel"),
        Stat(label="Adapter ID", value="1-Wire PSID chip, center pin"),
        Stat(label="Battery", value="6-cell 96 Wh · 11.7 V"),
        Stat(label="ExpressCharge 2", value="0→80% in 35 min, powered off (Dell's rating)"),
        Stat(label="USB-C charging", value="USB PD supported · 90 W minimum"),
        Stat(label="GPU power", value="RTX 5090 Laptop · 175 W TGP (Dell's figure)"),
        Stat(label="CPU", value="Core Ultra 9 275HX"),
        Stat(label="Cooling", value="Cryo-chamber (vapor chamber + pipes)"),
    ],
    sources=[
        SourceLink(
            label="Dell — 18 Area-51 (AA18250) battery specs: 96 Wh, 11.7 V, ExpressCharge 2",
            url="https://www.dell.com/support/manuals/en-us/alienware-area-51-aa18250-gaming-laptop/alienware-18-area-51-aa18250-owners-manual/battery?guid=guid-085998d3-f81d-4397-b195-4fc447e3e83a&lang=en-us",
        ),
        SourceLink(
            label="Dell — 18 Area-51 (AA18250) adapter and USB PD power requirements",
            url="https://www.dell.com/support/manuals/en-us/alienware-area-51-aa18250-gaming-laptop/alienware-18-area-51-aa18250-owners-manual/power-requirements-for-computers-shipped-with-6-cell-96-wh-battery?guid=guid-0bd5b1fb-c60f-42dd-8a5d-60ef19fbe41d&lang=en-us",
        ),
        SourceLink(
            label="Dell KB — under-voltage protection after an undersized adapter (m-/x-series)",
            url="https://www.dell.com/support/kbdoc/en-us/000218837/no-power-after-shut-down-using-the-incorrect-ac-adapter-on-alienware-gaming-laptops",
        ),
        SourceLink(
            label="Dell KB — AC adapter troubleshooting and BIOS recognition",
            url="https://www.dell.com/support/kbdoc/en-us/000125125/how-to-troubleshoot-ac-adapter-issues",
        ),
        SourceLink(
            label="Wccftech, CES 2026 — 18 Area-51: 175 W TGP + 105 W CPU, 280 W total (reported)",
            url="https://wccftech.com/alienware-2026-laptop-16x-aurora-18-16-area-51-16-oled-brand-new-entry-level-ultra-slim-models/",
        ),
    ],
    photo=Photo(
        url="/alienware-interior.jpg",
        caption=(
            "The same service photo, and not an 18 Area-51: "
            + _INTERIOR_SHOWS + " Its dual-fan, center-motherboard, "
            "front-battery layout is the one the 18 Area-51 broadly carries "
            "forward."
        ),
        credit="Dell Alienware service photo",
        hotspots=_INTERIOR_HOTSPOTS,
    ),
)

# ---------------------------------------------------------------------------
# Alienware 16 Aurora (AC16250) — a schematic, not a traced interior (DCI-342)
# ---------------------------------------------------------------------------
# Dell's owner's manual was read for its specification tables (2026-12-29); its
# interior was not traced, so nothing here is drawn from the machine. The blocks sit where the 18-inch
# floorplan puts them, because that is the vocabulary the trace lights. Each
# description keeps to what Dell's product page says about the part and marks
# what the twin assumes.

_AURORA_FAN = (
    "One of two fans. Dell's page says they pull air in from the top and the "
    "bottom and push it out through four vents. Where each fan sits in this "
    "drawing is schematic."
)
_AURORA_REGIONS: dict[str, tuple[str, str]] = {
    "fan-left": ("Fan · left", _AURORA_FAN),
    "fan-right": ("Fan · right", _AURORA_FAN),
    "heatpipes": (
        "Heat pipes",
        "Three copper heat pipes carry heat from the processor and the "
        "graphics chip to the fans (Dell's product page). Dell calls the "
        "airflow structure around them the Cryo-Chamber.",
    ),
    "dc-in": (
        "DC-in jack",
        "The power-adapter port, on the rear edge beside the two USB-C "
        "ports and HDMI in Dell's ports view. Dell's owner's manual gives "
        "both adapters 19.5 V and a round plug 7.4 mm across, 5.1 mm inside. "
        "That a pin in the plug names the adapter's wattage is the twin's "
        "assumption, from Dell's other barrel adapters.",
    ),
    "cpu": (
        "CPU",
        "Intel Core 7 240H, 10 cores. Dell's page allows it up to 45 W in "
        "this chassis, which is also Intel's base power for the part. A Core "
        "9 270H is sold on the RTX 5070 build.",
    ),
    "gpu": (
        "GPU die",
        "GeForce RTX 4050, 5050, 5060 or 5070 by build. Dell's page allows "
        "up to 85 W of graphics power and 115 W for the processor and "
        "graphics together. It does not give each chip's own figure.",
    ),
    "vram": (
        "GPU memory",
        "8 GB of GDDR7 on the RTX 50-series builds and 6 GB of GDDR6 on the "
        "RTX 4050 (Dell's configuration pages).",
    ),
    "ec": (
        "Embedded controller",
        "The always-on controller that reads the adapter, sets the power "
        "budget and runs the fans. Assumed to do the same job here as on the "
        "18-inch machines.",
    ),
    "charger": (
        "Charger · power path",
        "The circuit that routes adapter power to the system and the "
        "battery, and lets the battery help when the adapter falls short. "
        "On the 130 W adapter that is where the last few watts of a full "
        "load come from.",
    ),
    "dimm": (
        "SO-DIMM slots",
        "Two user-upgradeable DDR5 SO-DIMM slots (Dell's product page); "
        "builds ship with 16 GB or 32 GB.",
    ),
    "ssd": (
        "M.2 SSD slots",
        "Two PCIe Gen 4 SSD slots (Dell's product page). The listed builds "
        "ship one M.2 2230 drive.",
    ),
    "wlan": (
        "Wi-Fi module",
        "MediaTek MT7925 Wi-Fi 7 with Bluetooth (Dell's product page).",
    ),
    "io-left": (
        "I/O · left",
        "Left edge, per Dell's ports view: Ethernet, one USB-A port and the "
        "headset jack.",
    ),
    "io-right": (
        "I/O · rear",
        "Rear edge, per Dell's ports view: one USB-A port, two USB-C ports "
        "(one with Power Delivery), HDMI 2.1 and the power-adapter port. The "
        "drawing keeps this block where the 18-inch floorplan has its right "
        "ports.",
    ),
    "battery": (
        "Battery · 60 or 96 Wh",
        "A 3-cell 60 Wh pack on the RTX 4050 build and a 6-cell 96 Wh pack "
        "on the others (Dell's configuration pages). Below 20% the twin "
        "stops it helping the adapter; that floor is the twin's rule.",
    ),
}


def _regions_aurora_16() -> list[Region]:
    """The 18-inch blocks, relabelled and redescribed for the 16 Aurora."""
    return [
        r.model_copy(
            update={
                "label": _AURORA_REGIONS[r.id][0],
                "description": _AURORA_REGIONS[r.id][1],
            }
        )
        for r in _regions_18_inch(vram="GDDR7")
    ]


_DELL_AURORA_16_URL = "https://www.dell.com/en-us/shop/laptop-computers/spd/alienware16auroraac16250"
_DELL_AURORA_16_ADAPTER_URL = "https://www.dell.com/support/manuals/en-us/alienware-aurora-ac16250-gaming-laptop/alienware-16-aurora-ac16250-owners-manual/power-adapter?guid=guid-f26b1c4b-c8be-4a81-9936-781588327ef5&lang=en-us"
_DELL_AURORA_16_REQUIRED_URL = "https://www.dell.com/support/manuals/en-us/alienware-aurora-ac16250-gaming-laptop/alienware-16-aurora-ac16250-owners-manual/power-adapter-requirements?guid=guid-3e75f5b2-3b5e-47d5-a4e8-e6695b60a1be&lang=en-us"
_DELL_AURORA_16_BATTERY_URL = "https://www.dell.com/support/manuals/en-us/alienware-aurora-ac16250-gaming-laptop/alienware-16-aurora-ac16250-owners-manual/battery?guid=guid-432571cc-1a45-4977-87b4-41215431818a&lang=en-us"
_INTEL_240H_URL = "https://www.intel.com/content/www/us/en/products/sku/241653/intel-core-7-processor-240h-24m-cache-up-to-5-20-ghz/specifications.html"

AURORA_16_ANATOMY = Anatomy(
    id="aurora-16",
    name="Alienware 16 Aurora",
    vendor="Dell (Alienware)",
    platform="16″ gaming laptop · Core 7 240H + RTX 4050 to 5070",
    year=2025,
    width=100,
    height=62,
    overview=L(
        novice=(
            "This is Dell's lowest-priced 16-inch Alienware. The drawing is "
            "a diagram and not a tracing of the real inside: it puts the "
            "same parts in the same places as the 18-inch laptops so you "
            "can follow the power the same way. What matters here is how "
            "small the power adapter is. The big laptops come with 280 or "
            "360 watts. This one comes with 130 or 180. Dell lets the "
            "processor and the graphics chip draw 115 watts between them, "
            "and the screen, memory and fans need about 20 more, which is "
            "the twin's estimate. That is 135 watts, a little more than the "
            "small adapter can give, so the battery fills the gap."
        ),
        plain=(
            "The 16 Aurora is Dell's entry 16-inch Alienware. This floorplan "
            "is a schematic: the blocks sit where the 18-inch machines have "
            "them, and it was not traced from the Aurora. The part to watch "
            "is the adapter. It is 130 W or 180 W, against 280 W or 360 W on "
            "the 18-inch models. Dell caps the processor and graphics "
            "together at 115 W, and with about 20 W for the rest of the "
            "machine (the twin's estimate) the laptop can ask for 135 W, "
            "which is 5 W more than the smaller adapter supplies."
        ),
        standard=(
            "Dell's entry 16-inch Alienware, drawn as a schematic on the "
            "18-inch floorplan and not traced from the machine. Dell's page "
            "caps CPU and GPU together at 115 W (85 W TGP and 45 W CPU "
            "ceilings) and lists 130 W and 180 W adapters. With an estimated "
            "20 W for the rest, the worst case is 135 W: 5 W over the small "
            "brick, 45 W under the large one."
        ),
        technical=(
            "Entry 16-inch Alienware; schematic on the 18-inch floorplan, "
            "not traced. Dell: 115 W combined CPU and GPU cap, 85 W TGP and "
            "45 W CPU ceilings, 130 W or 180 W adapter. Estimated 20 W rest "
            "gives a 135 W worst case, 5 W over the 130 W brick."
        ),
        expert=(
            "16 Aurora, schematic layout. 115 W combined cap (85 W TGP, 45 "
            "W CPU), 130 W or 180 W brick; 135 W worst case with an "
            "estimated 20 W rest."
        ),
    ),
    regions=_regions_aurora_16(),
    stats=[
        Stat(label="Adapter", value="130 W or 180 W (Dell's product page)"),
        Stat(label="Adapter volts and plug", value="19.5 V · 7.4 mm barrel (Dell's manual)"),
        Stat(label="Battery", value="3-cell 60 Wh or 6-cell 96 Wh"),
        Stat(label="CPU and GPU together", value="up to 115 W (Dell's figure)"),
        Stat(label="GPU power", value="up to 85 W · per-build figure unpublished"),
        Stat(label="CPU", value="Core 7 240H · up to 45 W"),
        Stat(label="Rest of the machine", value="about 20 W (the twin's estimate)"),
        Stat(label="Cooling", value="2 fans · 3 copper heat pipes · 4 vents"),
    ],
    sources=[
        SourceLink(
            label="Dell — Alienware 16 Aurora (AC16250) product page: adapters, batteries, 115 W / 85 W / 45 W limits",
            url=_DELL_AURORA_16_URL,
        ),
        SourceLink(
            label="Intel — Core 7 240H specifications: 45 W base power, 115 W maximum turbo power",
            url=_INTEL_240H_URL,
        ),
        SourceLink(
            label="Dell — Alienware 16 Aurora AC16250 Owner's Manual, Power adapter: 19.5 V, 6.67 A or 9.23 A, 7.40 mm plug",
            url=_DELL_AURORA_16_ADAPTER_URL,
        ),
        SourceLink(
            label="Dell — Alienware 16 Aurora AC16250 Owner's Manual, Power adapter requirements by graphics chip",
            url=_DELL_AURORA_16_REQUIRED_URL,
        ),
        SourceLink(
            label="Dell — Alienware 16 Aurora AC16250 Owner's Manual, Battery: 60 Wh and 96 Wh, both 11.7 V",
            url=_DELL_AURORA_16_BATTERY_URL,
        ),
    ],
    photo=Photo(
        url="/alienware-interior.jpg",
        caption=(
            "The same service photo, and not a 16 Aurora: "
            + _INTERIOR_SHOWS + " It is here as a key to the drawing's "
            "blocks. The 16 Aurora's own interior was not photographed or "
            "traced for this twin."
        ),
        credit="Dell Alienware service photo",
        hotspots=_INTERIOR_HOTSPOTS,
    ),
)

ANATOMIES: dict[str, Anatomy] = {
    a.id: a for a in (M18_R2_ANATOMY, AREA51_18_ANATOMY, AURORA_16_ANATOMY)
}
