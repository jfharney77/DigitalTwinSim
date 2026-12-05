"""Map of a Dell Pro 5 Micro and its power path, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of where the watts go, not a board
photo (project scope guardrail).

The drawing is built around one boundary, the chassis wall. Left of it is
what sits outside the 1.17-litre box: the wall outlet, the external AC
adapter, and the bus-powered devices the USB ports feed. Right of it is the
box. Its left edge is a column of connectors (the DC-in jack level with the
adapter, the USB ports level with the devices they power), and its interior
is laptop parts: on-board voltage regulators, the embedded controller, a
mobile Core Ultra processor under a heatsink with one blower, two SO-DIMMs,
two M.2 SSDs and a Wi-Fi card.

The geometry makes the twin's argument in space. The only region that
converts AC to DC is outside the chassis; nothing of that kind is drawn
inside. The heatsink and blower are the largest thing in the box and sit
directly over the processor. And the adapter is drawn larger than the
processor it feeds, which is roughly true of the real objects.
"""

from __future__ import annotations

from .leveling import L
from .models import DeskAnatomy, DeskRegion, SourceLink, Stat, Photo

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_OPTIPLEX_3060_MICRO = Photo(
    url="/photos/optiplex-3060-micro-1600.webp",
    caption="A Dell OptiPlex 3060 Micro, an earlier generation of Dell's one-litre desktop, not the Pro 5 Micro this twin models. There is no power supply in a case this size; it sits outside, as a brick.",
    credit="Cjp24 · CC BY-SA 4.0 · Wikimedia Commons",
)

ANATOMY = DeskAnatomy(
    id="pro-5-micro-p5m1260",
    name="Dell Pro 5 Micro (P5M1260) · 90 W external adapter",
    vendor="Dell Technologies",
    form_factor="Micro desktop, 182 x 178 x 36 mm, about 1.17 litres (StorageReview)",
    generation="Intel Core Ultra Series 3 (Panther Lake) mobile processors",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "The Dell Pro 5 Micro is a desktop computer about the size of a "
            "thick paperback: a little over one litre. It is that small "
            "because it is built from the parts of a laptop. The processor "
            "is a laptop processor, the memory is on the short sticks "
            "laptops use (called SO-DIMMs), the drives are the gum-stick "
            "kind (called M.2), and the power supply is not inside the box "
            "at all. It is the brick on the floor, the same sort of adapter "
            "a laptop has. This map is drawn around the wall of the box. On "
            "the left, outside, are the wall socket, the adapter, and the "
            "gadgets you plug into the USB ports. On the right is the box "
            "itself. The adapter is rated at 90 watts, and that number is "
            "the whole machine's allowance: the processor, the memory, the "
            "drives, the fan and anything the USB ports power all share it. "
            "Inside, the biggest thing is the metal heatsink and its one "
            "fan, sitting on top of the processor. A small box with one fan "
            "can only get rid of so much heat, so after the first burst of "
            "a long job the machine runs a little slower. That is the price "
            "of the size. Next to nothing was given up in what it can do "
            "day to day; what was given up is headroom."
        ),
        plain=(
            "The Dell Pro 5 Micro is a 1.17-litre desktop built from laptop "
            "parts: a mobile processor, SO-DIMM memory (the short modules "
            "laptops use), M.2 solid-state drives, and an external power "
            "adapter in place of an internal power supply. The map is drawn "
            "around the chassis wall. Outside, on the left, are the wall "
            "outlet, the 90 W adapter and the devices the USB ports power. "
            "Inside, on the right, a column of connectors leads to the "
            "voltage regulators, the processor under its heatsink and "
            "single blower, the memory, the drives and the Wi-Fi card. The "
            "adapter's 90 W rating is the budget for all of it, including "
            "whatever the ports hand on to other devices. The heatsink is "
            "the largest thing in the box, and it is still small, so a long "
            "all-core job settles a few percent below its opening speed. "
            "The trade is a ceiling on power and heat in exchange for a "
            "desktop that fits behind a monitor."
        ),
        standard=(
            "The Dell Pro 5 Micro (P5M1260) is a 1.17-litre desktop built "
            "from laptop parts, and this map is drawn around the boundary "
            "that follows from that: the chassis wall. Outside it, on the "
            "left, are the wall outlet, the external 90 W AC adapter (a "
            "4.5 mm barrel plug at 19.5 V; a 100 W USB Type-C adapter is "
            "the alternative), and the bus-powered devices the USB ports "
            "feed. Inside, a column of connectors on the chassis edge leads "
            "to the on-board voltage regulators, an embedded controller "
            "with Intel vPro management, a mobile Intel Core Ultra Series 3 "
            "processor (up to the Core Ultra 7 366H) under a heatsink with "
            "one blower, two DDR5 SO-DIMM slots, two M.2 SSD slots and an "
            "M.2 Wi-Fi card. There is no AC-to-DC supply in the box and no "
            "slot for a graphics card. The adapter's rating is therefore "
            "the whole machine's power budget, shared by the processor, "
            "the memory, the drives, the fan and whatever the ports deliver "
            "to other devices. The heat ceiling is the other half of the "
            "trade: StorageReview's 30-minute all-core loop settled at "
            "about 95% of its first pass. The watts in this twin are "
            "illustrative; Dell publishes the adapter ratings and not the "
            "draw."
        ),
        technical=(
            "P5M1260: 1.17 L, 182 x 178 x 36 mm. Outside the chassis: mains, "
            "a 90 W 19.5 V barrel adapter (or 100 W USB-C PD), bus-powered "
            "USB loads. Chassis edge: DC-in, USB, HDMI and DisplayPort, "
            "1 GbE, one option-module bay. Inside: DC-DC regulators, EC "
            "plus vPro Enterprise with AMT, Core Ultra 5 335 or Core Ultra "
            "7 366H (4P + 8E + 4LPE, 25 W base) under a heatsink and one "
            "blower, 2 x DDR5 SO-DIMM (16 to 64 GB), 2 x M.2 2230/2280, "
            "M.2 2230 WLAN. No internal AC-DC stage, no card slot. Budget: "
            "sum of all loads including downstream USB must not exceed the "
            "adapter rating. Thermal ceiling: sustained all-core about "
            "0.954 of first pass (StorageReview). Per-component watts are "
            "illustrative."
        ),
        expert=(
            "1.17 L, mobile H-class SoC, 2 x SO-DIMM, 2 x M.2, one blower. "
            "External 90 W brick (or 100 W USB-C PD) is the only AC-DC "
            "stage and the whole budget, USB loads included. Sustained "
            "about 0.954 of burst (StorageReview)."
        ),
    ),
    regions=[
        # ---- Outside the box ---------------------------------------------
        DeskRegion(
            id="mains", kind="mains", label="Wall outlet", zone="outside",
            x=3, y=4, w=17, h=10,
            description=(
                "Alternating current from the building. Nothing in the "
                "chassis touches it: the conversion to low-voltage direct "
                "current happens in the adapter, on the floor."
            ),
        ),
        DeskRegion(
            id="adapter", kind="adapter", label="90 W adapter", zone="outside",
            x=3, y=20, w=17, h=14,
            description=(
                "The external AC adapter, the machine's only AC-to-DC "
                "conversion stage. The unit StorageReview tested shipped "
                "with a 90 W adapter on a 4.5 mm barrel plug (19.5 V, "
                "4.62 A); a 100 W USB Type-C adapter is offered at the same "
                "price, and the rear Type-C port accepts 100 W, so a "
                "monitor or dock that supplies USB Power Delivery can be "
                "the adapter. Its rating is the budget for everything in "
                "the box and everything the ports power. Its conversion "
                "loss is shed here, outside the chassis, which is heat the "
                "blower never has to move. The same idea appears in the "
                "DellAlienware and DellThunderboltDock twins; the "
                "DellProMaxTowerT2 twin is the opposite case, with the "
                "supply inside the case and sized for a graphics card."
            ),
        ),
        DeskRegion(
            id="usb-devices", kind="peripheral", label="USB devices", zone="outside",
            x=3, y=40, w=17, h=14,
            description=(
                "Bus-powered devices: portable drives, a webcam, a phone "
                "charging. They have no supply of their own, so every watt "
                "they use comes through the Pro 5 Micro's ports and out of "
                "the same adapter budget. The power is delivered here, "
                "outside the box, so it is not heat the blower removes."
            ),
        ),
        # ---- The chassis edge --------------------------------------------
        DeskRegion(
            id="dc-in", kind="dcin", label="DC in", zone="chassis",
            x=28, y=20, w=5, h=14,
            description=(
                "The 4.5 mm DC-in jack. Direct current at 19.5 V arrives "
                "here, already converted. The rear USB Type-C port "
                "(20 Gbit/s, DisplayPort Alt Mode) can take the machine's "
                "power in its place at up to 100 W, which lets one cable "
                "from a monitor carry both power and picture. Either way, "
                "this is the single point where the budget enters."
            ),
        ),
        DeskRegion(
            id="usb-ports", kind="usb", label="USB ports", zone="chassis",
            x=28, y=40, w=5, h=14,
            description=(
                "Seven fixed USB ports: on the front a 5 Gbit/s Type-A and "
                "a 10 Gbit/s Type-C; on the rear two USB 2.0 with Smart "
                "Power On, two 5 Gbit/s Type-A, and the 20 Gbit/s Type-C. "
                "Each one is a small power outlet. What they deliver to "
                "bus-powered devices is drawn from the adapter like any "
                "internal load. Dell does not publish a combined power "
                "limit for the ports."
            ),
        ),
        DeskRegion(
            id="module-bay", kind="module", label="Option port", zone="chassis",
            x=28, y=4, w=5, h=10,
            description=(
                "One configurable rear bay, fitted at order time. "
                "StorageReview lists the choices: USB Type-C with "
                "DisplayPort Alt Mode, DisplayPort 2.1, HDMI 2.1, VGA, two "
                "USB Type-A, PS/2 with serial, serial alone, 1 GbE fibre, "
                "or a dual DisplayPort 1.4a module that raises the display "
                "count to six. It is the machine's one expansion point: "
                "there is no slot for a card."
            ),
        ),
        # ---- Inside the box ----------------------------------------------
        DeskRegion(
            id="regulators", kind="regulator", label="Voltage regulators", zone="chassis",
            x=36, y=20, w=10, h=14,
            description=(
                "On-board DC-to-DC converters that step the adapter's "
                "19.5 V down to what each part uses: about a volt for the "
                "processor's cores, a little more for memory, 3.3 V and 5 V "
                "for drives and ports. They convert DC to DC only. Their "
                "losses are counted in this twin's platform column, and the "
                "split is illustrative."
            ),
        ),
        DeskRegion(
            id="management", kind="management", label="EC + vPro", zone="chassis",
            x=36, y=40, w=10, h=14,
            description=(
                "The embedded controller (EC), a microcontroller that "
                "watches the power button, sequences the rails and drives "
                "the fan, and Intel vPro Enterprise with Active Management "
                "Technology (AMT), which lets an administrator reach the "
                "machine over the wired network while the operating system "
                "is down. Both run on standby power from the moment the "
                "adapter is connected. The standby draw shown is "
                "illustrative."
            ),
        ),
        DeskRegion(
            id="cooling", kind="cooling", label="Heatsink + blower", zone="chassis",
            x=50, y=4, w=30, h=16,
            description=(
                "A heatsink over the processor and one blower that pushes "
                "air through it. It is the largest part in the box and the "
                "reason sustained work runs below burst: a litre of chassis "
                "and one fan can move only so much heat. Dell says the "
                "system runs about 10% cooler than the previous model "
                "(reported by Liliputing; the test conditions are not "
                "given). StorageReview found no processor temperature "
                "sensor its tools could read, so this twin shows fan duty "
                "and heat to remove, both illustrative, and no temperature."
            ),
        ),
        DeskRegion(
            id="soc", photo=PHOTO_OPTIPLEX_3060_MICRO, kind="soc", label="Core Ultra 7 366H", zone="chassis",
            x=50, y=22, w=14, h=12,
            description=(
                "An Intel Core Ultra Series 3 (Panther Lake) mobile "
                "processor, soldered to the board as in a laptop. The Core "
                "Ultra 7 366H vPro has 16 cores (4 performance, 8 "
                "efficient, 4 low-power efficient), 16 threads, up to "
                "4.8 GHz, a 25 W base power and integrated graphics with "
                "four Xe3 cores; the Core Ultra 5 335 vPro is the 8-core "
                "option. The neural processing unit (NPU) is rated at 50 "
                "TOPS (47 on the 335), which is what makes this, in Dell's "
                "words, its first Pro desktop to support Copilot+. The "
                "DellXPS14 twin runs the same processor family on a "
                "battery. The power limits Dell sets for burst and "
                "sustained work are not published; this twin's 60 W and "
                "52 W are illustrative."
            ),
        ),
        DeskRegion(
            id="sodimm-a", kind="memory", label="SO-DIMM 1", zone="chassis",
            x=68, y=22, w=12, h=5,
            description=(
                "The first of two DDR5 SO-DIMM slots. A SO-DIMM (small "
                "outline dual in-line memory module) is the short memory "
                "stick laptops use. The two slots take 16 to 64 GB in "
                "total at 5600, 6400 or 7200 MT/s depending on processor "
                "and configuration. Being socketed, the memory can be "
                "replaced, unlike the soldered LPDDR5X in the XPS 14."
            ),
        ),
        DeskRegion(
            id="sodimm-b", kind="memory", label="SO-DIMM 2", zone="chassis",
            x=68, y=29, w=12, h=5,
            description=(
                "The second SO-DIMM slot, identical to the first. "
                "StorageReview's unit carried two 32 GB DDR5-5600 modules. "
                "Notebookcheck notes the machine cannot currently be "
                "ordered with error-correcting (ECC) memory."
            ),
        ),
        DeskRegion(
            id="m2-a", kind="storage", label="M.2 SSD 1", zone="chassis",
            x=50, y=38, w=14, h=7,
            description=(
                "The first of two M.2 slots for solid-state drives, "
                "accepting the 2230 and 2280 lengths; Dell lists the bus "
                "speed as up to PCIe Gen 4. The work is kept here, on the "
                "desk, which is the opposite of the DellThinClient twin: "
                "that machine shares this chassis size and stores nothing "
                "of the user's."
            ),
        ),
        DeskRegion(
            id="m2-b", kind="storage", label="M.2 SSD 2", zone="chassis",
            x=50, y=47, w=14, h=7,
            description=(
                "The second M.2 SSD slot, identical to the first. Two "
                "drives allow a mirrored pair or a separate data volume. "
                "The largest configuration Notebookcheck reports is 2 TB."
            ),
        ),
        DeskRegion(
            id="wifi", kind="wireless", label="Wi-Fi card", zone="chassis",
            x=68, y=38, w=12, h=7,
            description=(
                "A third M.2 slot, 2230 length, for the wireless card: "
                "Intel Wi-Fi 7 BE211 with Bluetooth 6.0 as tested, with "
                "Intel BE213 and MediaTek Wi-Fi 6E MT7922 as the other "
                "options (StorageReview). An external antenna connector is "
                "optional."
            ),
        ),
        DeskRegion(
            id="video-out", kind="video", label="HDMI + DP", zone="chassis",
            x=84, y=22, w=12, h=12,
            description=(
                "HDMI 2.1 and DisplayPort 1.4a outputs on the rear, driven "
                "by the processor's integrated graphics. With the Type-C "
                "port's DisplayPort Alt Mode the base machine runs three "
                "displays, four with DisplayPort daisy-chaining. There is "
                "no discrete graphics option of any kind."
            ),
        ),
        DeskRegion(
            id="ethernet", kind="network", label="1 GbE", zone="chassis",
            x=84, y=38, w=12, h=16,
            description=(
                "The RJ45 gigabit Ethernet port on an Intel i219-LM "
                "controller. It is the path vPro's Active Management "
                "Technology uses to reach the machine while it is off, so "
                "it stays live on standby power."
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro 5 Micro (P5M1260)"),
        Stat(label="Size", value="182 x 178 x 36 mm, about 1.17 litres, 1.10 to 1.32 kg (StorageReview)"),
        Stat(label="Processors", value="Intel Core Ultra 5 335 vPro · Core Ultra 7 366H vPro (16 cores, 25 W base)"),
        Stat(label="Memory", value="Two DDR5 SO-DIMM slots, 16 to 64 GB"),
        Stat(label="Storage", value="Two M.2 2230/2280 SSD slots, plus an M.2 2230 slot for Wi-Fi"),
        Stat(label="Power", value="External: 90 W 4.5 mm barrel (19.5 V, 4.62 A) or 100 W USB Type-C"),
        Stat(label="AC-to-DC supplies inside the chassis", value="None"),
        Stat(label="Expansion", value="One option-port bay; no card slot"),
        Stat(label="Sustained all-core vs first pass", value="About 95% over 30 minutes (StorageReview, Cinebench loop)"),
        Stat(label="Thermals (Dell's claim)", value="About 10% cooler than the previous model (via Liliputing)"),
        Stat(label="Availability", value="On sale since spring 2026 (Liliputing: from March 31; Notebookcheck: worldwide by April 8)"),
        Stat(label="Watts in this twin", value="Illustrative, except the adapter ratings and the 25 W base power"),
    ],
    sources=[
        SourceLink(
            label="StorageReview — Dell Pro 5 Micro review, November 2026 (model P5M1260, dimensions, processors, SO-DIMM and M.2 slots, 90 W barrel / 100 W USB-C adapters, ports, option modules, 30-minute Cinebench loop)",
            url="https://www.storagereview.com/review/dell-pro-5-micro-review",
        ),
        SourceLink(
            label="Liliputing — Dell Pro 5 Micro is an Intel Panther Lake mini PC for business, March 2026 (launch specifications, Dell's Copilot+ and 10%-cooler claims, availability from March 31)",
            url="https://liliputing.com/dell-pro-5-micro-is-an-intel-panther-lake-mini-pc-for-business/",
        ),
        SourceLink(
            label="Notebookcheck — Dell releases new mini PC globally with Intel Panther Lake and up to 64 GB RAM, April 2026 (worldwide sale, prices, 2 TB maximum, no ECC option)",
            url="https://www.notebookcheck.net/Dell-releases-new-mini-PC-globally-with-Intel-Panther-Lake-and-up-to-64-GB-RAM.1268798.0.html",
        ),
        SourceLink(
            label="Notebookcheck — Dell launches new mini PC with up to 64 GB RAM and Intel Panther Lake (launch report; adapter options, seen in search results only)",
            url="https://www.notebookcheck.net/Dell-launches-new-mini-PC-with-up-to-64-GB-RAM-and-Intel-Panther-Lake.1258704.0.html",
        ),
        SourceLink(
            label="Dell — Dell Pro 5 Micro P5M1260 Setup and Specifications (confirms the product name and model number; the specification tables did not load when this twin was written)",
            url="https://www.dell.com/support/manuals/en-us/dell-pro-p5m1260-micro/dellpro5-micro-p5m1260_ss_a00",
        ),
        SourceLink(
            label="Dell — Setup and Specifications, PDF edition (not opened)",
            url="https://dl.dell.com/content/manual28210416-dell-pro-5-micro-p5m1260-setup-and-specifications.pdf?language=en-us",
        ),
    ],
)


DAY_INTRO_TITLE = L(
    novice="One working day on a 90-watt allowance",
    plain="A day on the adapter: every watt has to fit in 90",
    standard="A day on the adapter: the brick is the budget",
    technical="Power ledger against a 90 W external adapter: standby, boot, idle, burst, sustained, ports loaded",
    expert="Adapter-budget ledger trace",
)

DAY_INTRO = L(
    novice=(
        "Follow a small desktop computer through one working day. The Dell "
        "Pro 5 Micro has no power supply inside it. Its power comes from a "
        "brick on the floor, the kind a laptop uses, and that brick can "
        "deliver 90 watts and no more. Everything shares that allowance: "
        "the processor, the memory, the drives, the fan, and anything you "
        "plug into the USB ports. Step through the day and watch the "
        "machine being plugged in, started, left idle, given a heavy job, "
        "kept on that job for half an hour, and then asked to power some "
        "USB gadgets as well. Two numbers to watch. Watts over budget "
        "stays at zero the whole day, even at the busiest moment, when "
        "only 5 watts are spare. And performance starts the heavy job at "
        "100 and settles at 95, because one small fan can only carry away "
        "so much heat. Those two limits are what a one-litre desktop costs."
    ),
    plain=(
        "Follow a Dell Pro 5 Micro through a working day on its external "
        "90 W adapter. The box has no internal power supply, so the "
        "adapter's rating is the budget for the processor, memory, drives, "
        "fan and whatever the USB ports power. The day goes from unplugged "
        "to standby, boot, idle, a burst of all-core work, the same work "
        "half an hour later, the same work with USB devices drawing 15 W, "
        "and sleep. Watch watts over budget stay at zero while headroom "
        "shrinks to 5 W, and watch performance settle from 100 to 95 once "
        "the heat catches up."
    ),
    standard=(
        "Follow a Dell Pro 5 Micro (Core Ultra 7 366H) through a working "
        "day on its external 90 W adapter. There is no power supply in the "
        "chassis, so the adapter's rating is the budget for everything: "
        "the processor package, memory, drives, the platform (fan, "
        "regulators, network), and whatever the USB ports deliver to other "
        "devices. Each step is a stretch of the day at constant draw, and "
        "the engine sums a five-column ledger against the rating. Watch "
        "over-budget watts read zero on every step while headroom falls to "
        "5 W with the ports loaded, and watch performance settle at 95% of "
        "the first pass during the sustained run, the figure StorageReview "
        "measured. The adapter ratings and that ratio are sourced; the "
        "watts per component are illustrative."
    ),
    technical=(
        "Trace on the 366H with the 90 W barrel adapter. Ledger per step: "
        "package + memory + storage + platform + ports = system; headroom "
        "= rating - system; overBudgetWatts = max(0, system - rating) = 0 "
        "throughout; peak 85 W with 15 W of downstream USB. Wall = system "
        "/ efficiency, with the loss outside the chassis. Sustained "
        "all-core 95% of first pass (StorageReview). Component watts and "
        "efficiency illustrative."
    ),
    expert=(
        "90 W brick, five-column ledger, over-budget 0 on every step, "
        "peak 85 W with USB loads. Sustained 95% of burst."
    ),
)


# Where the watts travel (future_enhancements/11). Three hops, each in the gap
# between two blocks so no marker crosses a label: wall to adapter, adapter to
# the DC jack, and the USB ports back out to what they feed. The rate on each
# is a trace field; nothing here states a number.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_POWER = dict(kind="power", unit="W")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="wall-to-adapter", label="AC from the wall", rate_field="wall_watts", **_POWER,
        points=[
            (_R["mains"].x + _R["mains"].w / 2, _R["mains"].y + _R["mains"].h),
            (_R["adapter"].x + _R["adapter"].w / 2, _R["adapter"].y),
        ],
    ),
    FlowPath(
        id="adapter-to-jack", label="DC from the adapter", rate_field="system_watts", **_POWER,
        points=[
            (_R["adapter"].x + _R["adapter"].w, _R["adapter"].y + _R["adapter"].h / 2),
            (_R["dc-in"].x, _R["dc-in"].y + _R["dc-in"].h / 2),
        ],
    ),
    FlowPath(
        id="ports-to-devices", label="Delivered through the USB ports", rate_field="ports_watts", **_POWER,
        points=[
            (_R["usb-ports"].x, _R["usb-ports"].y + _R["usb-ports"].h / 2),
            (_R["usb-devices"].x + _R["usb-devices"].w, _R["usb-devices"].y + _R["usb-devices"].h / 2),
        ],
    ),
]})
