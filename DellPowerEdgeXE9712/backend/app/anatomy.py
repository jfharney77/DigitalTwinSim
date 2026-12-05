"""Rack-anatomy data: a PowerEdge XE9712 (GB200 NVL72) rack, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over exact rack units (project scope
guardrail).

The view is a front-of-rack elevation. A real XE9712 carries 18 compute
trays and 9 NVLink switch trays; this floorplan shows four compute trays and
two switch trays — enough to see the pattern without drawing 27 slivers.
Power shelves sit at the top, the NVLink switch trays sit in the middle of
the rack (they are physically central so the copper cable runs to every
compute tray stay short), and the liquid loop — the in-rack CDU and the
vertical supply/return manifolds — frames the right edge and the bottom.
Every compute tray is the same building block; the rack's power comes from
the fabric fusing them, not from any tray being special.
"""

from __future__ import annotations

from twinkit.glossary import term
from .leveling import L
from .models import Photo, RackAnatomy, RackRegion, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell or NVIDIA product image — with an honest credit line.
RACK_ILLO = Photo(
    url="/xe9712-rack.svg",
    caption=(
        "A PowerEdge XE9712 rack, schematically: power shelves feeding a DC "
        "busbar, 18 GB200 compute trays (four drawn), 9 NVLink switch trays "
        "at mid-rack (two drawn), and the liquid-cooling loop — CDU and "
        "manifolds — that must flow before any GPU powers on."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)


# --- Per-tray region descriptions (shared across all drawn trays) ------------

_GPU_DESC = (
    L(
        standard=(
            "The tray's four NVIDIA Blackwell GPUs — two per GB200 superchip, "
            "mounted under cold plates instead of finned heatsinks (the tray keeps "
            "only a few small fans for the parts that have no cold plate). Each GPU "
            "carries HBM3e stacked memory and can draw on the order of a kilowatt, "
            "which is why it is liquid-cooled and why the whole rack's power story "
            "is really the GPU story. Until the NVLink fabric fuses, these four can "
            "talk only to each other and their tray's Grace CPUs."
        ),
        novice=(
            "These are the tray's four NVIDIA Blackwell GPUs, the graphics "
            "processors that do the AI work. There are two on each GB200 "
            "superchip board. They sit under cold plates, metal blocks with "
            "liquid flowing through them, where an ordinary server would "
            "have metal fins and fans. The tray keeps only a few small "
            "fans, for the parts that have no cold plate. Each GPU has its "
            "own fast memory, called HBM3e, stacked in layers beside it. "
            "Each can draw something like a kilowatt of power. That is why "
            "it is cooled by liquid, and why the story of the whole rack's "
            "power is really the story of its GPUs. Until the NVLink "
            "switches join everything together, these four can talk only to "
            "one another and to the Grace processors in their own tray."
        ),
        expert=(
            "Four Blackwell GPUs, two per GB200 superchip, under cold "
            "plates (small fans only for parts without one). HBM3e on each "
            "and about a kilowatt apiece, hence liquid. Until the NVLink "
            "fabric fuses they reach only each other and their tray's Grace "
            "CPUs."
        ),
    )
)

_CPU_DESC = (
    L(
        standard=(
            "The tray's two NVIDIA Grace CPUs — 72-core Arm processors, one per "
            "GB200 superchip. Grace is not the star here; it is the feeder. Each "
            "Grace connects to its two Blackwell GPUs over NVLink-C2C (a "
            "chip-to-chip link far faster than PCIe) and holds LPDDR5X memory the "
            "GPUs can reach directly, so data staging never bottlenecks on a "
            "traditional host bus. The tray boots like an ordinary Arm server "
            "before its GPUs wake."
        ),
        novice=(
            "These are the tray's two NVIDIA Grace CPUs. A CPU is the "
            "general-purpose processor of a computer. Each of these has 72 "
            "cores and uses the Arm design, and there is one on each GB200 "
            "superchip board. Grace is not the main attraction in this "
            "rack. Its job is to keep the GPUs supplied. Each Grace is "
            "joined to its two Blackwell GPUs by NVLink-C2C, a direct "
            "chip-to-chip link that is far faster than PCIe, the usual "
            "connection between a CPU and a GPU. Each also holds memory, "
            "called LPDDR5X, that the GPUs can reach directly. So getting "
            "data ready for the GPUs is never held up by a slow "
            "conventional connection. The tray starts up like an ordinary "
            "Arm server, and its GPUs wake afterwards."
        ),
        expert=(
            "Two Grace CPUs, 72-core Arm, one per GB200 superchip: the "
            "feeder. Each links to its two Blackwell GPUs over NVLink-C2C "
            "and holds LPDDR5X the GPUs reach directly. The tray boots as "
            "an ordinary Arm server before its GPUs wake."
        ),
    )
)

_NIC_DESC = (
    L(
        standard=(
            "The tray's scale-out networking: NVIDIA ConnectX NICs and BlueField "
            "DPUs (data processing units — NICs with their own Arm cores that "
            "offload networking, storage, and security from the host). NVLink joins "
            "the 72 GPUs inside the rack; these ports join the rack to other "
            "racks and to storage over InfiniBand or Spectrum-X Ethernet at 400–800 "
            "Gb/s. Training at AI-factory scale uses both fabrics at once."
        ),
        novice=(
            "This is the tray's connection to the world outside the rack. "
            "It is made of NVIDIA ConnectX network cards and BlueField "
            "DPUs. A DPU, or data processing unit, is a network card with "
            "its own Arm processors, and it takes networking, storage and "
            "security work off the tray's main processor. NVLink joins the "
            "72 GPUs inside the rack. These ports join the rack to other "
            "racks and to storage. They use either InfiniBand or Spectrum-X "
            "Ethernet, two kinds of network, at 400 to 800 gigabits per "
            "second. Training at the scale of an AI factory uses both kinds "
            "of connection, inside the rack and between racks, at the same "
            "time."
        ),
        expert=(
            "Scale-out networking: ConnectX NICs and BlueField DPUs. NVLink "
            "joins the 72 GPUs in the rack; these ports join racks and "
            "storage over InfiniBand or Spectrum-X at 400–800 Gb/s. "
            "Training at factory scale uses both fabrics at once."
        ),
    )
)


def _tray(idx: int, y0: float) -> list[RackRegion]:
    """One GB200 compute tray as a horizontal slice of the elevation."""
    s = f"t{idx}"
    tag = f"Tray {idx}"
    h = 12.0
    return [
        RackRegion(
            id=f"gpu-{s}", kind="gpu", label=f"4× Blackwell · {tag}",
            x=2, y=y0, w=36, h=h, description=_GPU_DESC,
        ),
        RackRegion(
            id=f"cpu-{s}", kind="compute", label="2× Grace",
            x=40, y=y0, w=24, h=h, description=_CPU_DESC,
        ),
        RackRegion(
            id=f"nic-{s}", kind="network", label="NIC / DPU",
            x=66, y=y0, w=28, h=h, description=_NIC_DESC,
        ),
    ]


ANATOMY = RackAnatomy(
    id="xe9712",
    name="PowerEdge XE9712 · GB200 NVL72 rack",
    vendor="Dell Technologies + NVIDIA",
    form_factor="Integrated liquid-cooled rack — 18 compute + 9 NVLink switch trays",
    generation="Dell AI Factory with NVIDIA (Grace Blackwell)",
    year=2024,
    width=100,
    height=86,
    overview=L(
        novice=(
            "This is not a computer that goes in a rack — it is a rack that is "
            "one computer. Inside are 72 graphics processors, the chips that do "
            "the mathematics behind modern artificial intelligence, and they "
            "are wired together so tightly that software sees them as a single "
            "enormous processor rather than 72 separate ones. Two things are "
            "worth watching. First, the coolant has to be flowing before the "
            "chips are allowed to power up: these processors produce so much "
            "heat that air cooling is not an option, so liquid comes first and "
            "silicon second. Second, the moment the 72 processors are joined "
            "into one is all-or-nothing — the counter goes straight from zero "
            "to 72. There is no halfway state where some of them are joined."
        ),
        plain=(
            "The XE9712 is a rack-scale AI system built around NVIDIA GB200 "
            "NVL72: 18 compute trays holding 36 Grace CPUs and 72 Blackwell "
            "GPUs, nine NVLink switch trays, power shelves feeding a DC busbar, "
            "and an in-rack cooling distribution unit. The subject is an "
            "integrated liquid-cooled rack rather than a box in a rack. Two "
            "moments define the trace: coolant flows before any silicon powers "
            "on, which inverts every air-cooled machine in this repo, and the "
            "NVLink fabric fuses all 72 GPUs into one domain atomically — the "
            "counter is zero, then 72, with nothing in between."
        ),
        standard=(
            "The PowerEdge XE9712 is Dell's rack-scale AI system built around "
            "NVIDIA GB200 NVL72. It is sold and shipped as one integrated, "
            "liquid-cooled rack: 18 compute trays carrying 36 NVIDIA Grace CPUs "
            "and 72 Blackwell GPUs, joined through 9 NVLink switch trays and a "
            "rear copper cable cartridge into a single NVLink domain — software "
            "sees something close to one enormous GPU with 13.4 TB of pooled "
            "HBM3e, which is what makes real-time trillion-parameter inference "
            "and large-model training practical. Trays draw DC from a shared "
            "busbar fed by power shelves, and nearly all of the rack's roughly "
            "120 kW leaves through the liquid loop: an in-rack CDU pumps coolant "
            "through manifolds to cold plates on every chip. This elevation "
            "shows four of the 18 compute trays and two of the 9 switch trays; "
            "the layout is a stylized mental model, not a rack-accurate drawing."
        ),
        technical=(
            "Rack-scale AI: GB200 NVL72 — 18 compute trays (36 Grace, 72 "
            "Blackwell), 9 NVLink switch trays, power shelves on a DC busbar, "
            "in-rack CDU. Phase order power → coolant → trayboot → gpuinit → "
            "fabric → fused → ready. Asserted: liquid precedes silicon (coolant "
            "before trayboot); power monotonic with its largest jump at "
            "gpuinit; NVLink training holds max dwell; trays boot in lockstep "
            "on -t1..-t4; and the fuse is atomic — gpusInDomain is 0 before "
            "fused and exactly 72 after, never partial."
        ),
        expert=(
            "GB200 NVL72 rack: 36 Grace / 72 Blackwell across 18 trays, 9 "
            "NVSwitch trays, busbar, in-rack CDU. Coolant-before-silicon "
            "asserted. Largest power step at gpuinit; NVLink training holds max "
            "dwell. Fuse is atomic: gpusInDomain ∈ {0, 72}, never partial."
        ),
    ),
    regions=[
        RackRegion(
            id="power-shelf-a", kind="power", label="Power shelf A",
            x=2, y=1, w=70, h=6,
            description=(
                L(
                    standard=(
                        "One of the rack's power shelves: banks of hot-swappable "
                        "rectifiers that convert facility AC into direct current "
                        "(Dell's spec sheet lists 33 kW shelves holding six 5,500 W "
                        "supplies each, delivering up to 54 V DC) and "
                        "feed the busbar — the copper spine running down the back of "
                        "the rack that every tray clips onto. Centralizing "
                        "rectification in shelves instead of giving each tray its "
                        "own power supplies is how a single rack distributes more "
                        "than 100 kW efficiently; lose one rectifier and the rest "
                        "carry the load."
                    ),
                    novice=(
                        "This is one of the rack's power shelves. A shelf is a drawer "
                        "of power converters called rectifiers, each of which can be "
                        "replaced while the rack is running. They turn the alternating "
                        "current (AC) from the building into direct current (DC). "
                        "Dell's spec sheet lists shelves rated at 33 kilowatts, each "
                        "holding six supplies of 5,500 watts and delivering up to 54 "
                        "volts DC. The shelves feed the busbar, a thick copper bar that "
                        "runs down the back of the rack like a spine, and every tray "
                        "clips onto it. Converting the power in shared shelves, where "
                        "each tray might otherwise have had its own power supplies, is "
                        "how one rack hands out more than 100 kilowatts without wasting "
                        "much. If one rectifier is lost, the others carry the load."
                    ),
                    expert=(
                        "A power shelf: hot-swap rectifiers converting facility AC to "
                        "DC (33 kW shelves of six 5,500 W supplies, up to 54 V DC, per "
                        "Dell's spec sheet) onto the busbar every tray clips to. "
                        "Centralized rectification distributes 100+ kW efficiently; the "
                        "rest carry a lost rectifier's load."
                    ),
                )
            ),
        ),
        RackRegion(
            id="mgmt", kind="management", label="Rack mgmt",
            x=74, y=1, w=20, h=6,
            description=(
                L(
                    standard=(
                        "The rack management switch and the management plane behind "
                        "it. Every tray's BMC (baseboard management controller — the "
                        "role iDRAC plays in a PowerEdge server) reports here, and "
                        "Dell OpenManage or NVIDIA Mission Control uses this path to "
                        "sequence power-on, watch cold-plate temperatures and "
                        "coolant flow, and enforce the interlock that keeps GPUs off "
                        "until the liquid loop is proven."
                    ),
                    novice=(
                        "This is the rack's management switch, with the management "
                        "system that sits behind it. Every tray has a BMC, or baseboard "
                        "management controller. That is a small computer that is "
                        "always on and looks after the tray, the role that iDRAC plays "
                        "in a PowerEdge server. Each BMC reports here. Dell OpenManage "
                        "or NVIDIA Mission Control, the two management programs, use "
                        "this route for three things. They power the rack on in the "
                        "right order. They watch the temperatures of the cold plates "
                        "and the flow of coolant. And they enforce the safety lock, "
                        "called an interlock, that keeps the GPUs switched off until "
                        "the liquid cooling has been shown to work."
                    ),
                    expert=(
                        "The rack management switch and plane. Every tray BMC reports "
                        "here; OpenManage or Mission Control sequences power-on, "
                        "watches cold-plate temperature and coolant flow, and enforces "
                        "the interlock that holds GPUs off until the loop is proven."
                    ),
                )
            ),
        ),
        *_tray(1, 9),
        *_tray(2, 23),
        RackRegion(
            id="nvswitch-a", kind="nvswitch", label="NVLink switch trays 1–5",
            x=2, y=38, w=45, h=8,
            description=(
                L(
                    standard=(
                        "NVLink switch trays — the scale-up fabric. Each tray "
                        "carries NVSwitch ASICs that cross-connect every GPU in the "
                        "rack; through the rear cable cartridge, each of the 72 GPUs "
                        "gets 1.8 TB/s into the fabric. The switch trays sit at "
                        "mid-rack so the copper runs to the farthest compute tray "
                        "stay short enough to skip optics entirely — copper is "
                        "cheaper, cooler, and more reliable at this scale."
                    ),
                    novice=(
                        "These are the NVLink switch trays. NVLink is NVIDIA's very "
                        "fast connection between GPUs, and these trays are what link "
                        "the GPUs inside the rack into one larger machine. Each tray "
                        "holds NVSwitch chips that connect every GPU in the rack to "
                        "every other. The connections run through a cartridge of cables "
                        "at the back, and each of the 72 GPUs can send and receive 1.8 "
                        "terabytes per second. The switch trays sit in the middle of "
                        "the rack. That keeps the copper cables to the farthest compute "
                        "tray short enough that no optical links, with their lasers "
                        "and glass fibre, are needed. With this many connections, "
                        "copper costs less, runs cooler and fails less often."
                    ),
                    expert=(
                        "NVLink switch trays, the scale-up fabric: NVSwitch ASICs "
                        "cross-connect every GPU through the rear cartridge at 1.8 TB/s "
                        "per GPU. Mid-rack placement keeps copper runs short enough to "
                        "skip optics."
                    ),
                )
            ),
        ),
        RackRegion(
            id="nvswitch-b", kind="nvswitch", label="NVLink switch trays 6–9",
            x=49, y=38, w=45, h=8,
            description=(
                L(
                    standard=(
                        "The rest of the NVLink switch complement (a real rack has "
                        "nine trays). Together they form one non-blocking all-to-all "
                        "fabric of roughly 130 TB/s — the thing that turns 72 "
                        "individual GPUs into a single NVL72 domain. It is the same "
                        "architectural move as PowerMax's InfiniBand Dynamic Fabric "
                        "between directors, but roughly an order of magnitude faster, "
                        "because model training moves tensors, not blocks."
                    ),
                    novice=(
                        "These are the rest of the NVLink switch trays. A real rack has "
                        "nine. Together they make one network in which every GPU can "
                        "reach every other at full speed without waiting for a free "
                        "path. It carries roughly 130 terabytes per second in total. "
                        "This is what turns 72 separate GPUs into a single group, which "
                        "NVIDIA calls an NVL72 domain. PowerMax, the storage system in "
                        "another twin, does something similar when it links its "
                        "controllers with an InfiniBand network. This one is roughly "
                        "ten times faster, because training an AI model moves tensors, "
                        "the large arrays of numbers a model is made of, where a storage "
                        "system moves blocks of data."
                    ),
                    expert=(
                        "The remaining switch trays (nine in a real rack): one "
                        "non-blocking all-to-all fabric of roughly 130 TB/s that makes "
                        "72 GPUs one NVL72 domain. The same move as PowerMax's "
                        "InfiniBand Dynamic Fabric, about an order of magnitude faster."
                    ),
                )
            ),
        ),
        *_tray(3, 48),
        *_tray(4, 62),
        RackRegion(
            id="power-shelf-b", kind="power", label="Power shelf B",
            x=2, y=77, w=45, h=6,
            description=(
                L(
                    standard=(
                        "The second power shelf group. Shelves are fed from separate "
                        "facility feeds so a single circuit failure derates the rack "
                        "instead of dropping it; the busbar simply draws more from "
                        "the surviving shelves. At around 120 kW per rack, power "
                        "engineering — feeds, shelves, busbar — is as much a part of "
                        "the product as the silicon."
                    ),
                    novice=(
                        "This is the second group of power shelves. The shelves are "
                        "supplied by separate power lines from the building. If one "
                        "circuit fails, the rack runs at reduced power but does not "
                        "shut down, and the busbar, the copper bar that feeds the "
                        "trays, simply takes more from the shelves that are still "
                        "working. A rack like this draws around 120 kilowatts. At that "
                        "level the power engineering, meaning the incoming lines, the "
                        "shelves and the busbar, is as much a part of the product as "
                        "the chips."
                    ),
                    expert=(
                        "The second shelf group, on separate facility feeds: a circuit "
                        "failure derates the rack and the busbar draws more from the "
                        "survivors. At around 120 kW, feeds, shelves and busbar are "
                        "part of the product."
                    ),
                )
            ),
        ),
        RackRegion(
            id="cdu", kind="cooling", label="CDU (liquid cooling)",
            x=49, y=77, w=45, h=6,
            description=(
                L(
                    standard=(
                        "The in-rack coolant distribution unit (CDU) — Dell's "
                        "PowerCool RCDU family. Pumps circulate treated coolant "
                        "through the manifolds and cold plates, and a heat exchanger "
                        "hands the heat to the facility water loop without ever "
                        "mixing the two. It primes and leak-checks the loop before "
                        "any GPU is allowed on, and at steady state it removes on "
                        "the order of 100+ kW — about ninety percent of the rack's "
                        "heat — through water rather than air."
                    ),
                    novice=(
                        "This is the coolant distribution unit, or CDU, built into the "
                        "rack. It belongs to Dell's PowerCool RCDU family. Its pumps "
                        "push treated coolant through the manifolds, the pipes that run "
                        "up the rack, and through the cold plates, the metal blocks "
                        "that sit on the hot chips. A heat exchanger then passes the "
                        "heat to the building's water system, and the two liquids never "
                        "mix. Before any GPU is allowed to switch on, the CDU fills "
                        "the pipes and checks them for leaks. Once the rack is running, "
                        "it carries away something over 100 kilowatts. That is about "
                        "ninety percent of the rack's heat, and it leaves in water and "
                        "not in air."
                    ),
                    expert=(
                        "The in-rack CDU (Dell PowerCool RCDU family). Pumps circulate "
                        "coolant through manifolds and cold plates; a heat exchanger "
                        "rejects to facility water. It primes and leak-checks before "
                        "any GPU powers on and removes 100+ kW at steady state, about "
                        "ninety percent of rack heat."
                    ),
                )
            ),
        ),
        RackRegion(
            id="manifold", kind="cooling", label="Manifolds",
            x=96, y=1, w=4, h=82,
            description=(
                L(
                    standard=(
                        (
                            "The vertical supply and return manifolds: "
                            + term("manifold", "pipes running the height of the rack that carry coolant from the CDU to every tray and back")
                            + ". Each tray taps in through blind-mate quick-disconnect "
                            "fittings, so a tray can be pulled for service without "
                            "draining the loop — the liquid-cooling equivalent of "
                            "hot-swap."
                        )
                    ),
                    novice=(
                        "These are the two upright manifolds, one for supply and one "
                        "for return. They are pipes that run the full height of the "
                        "rack. They carry coolant from the cooling unit (the CDU) to "
                        "every tray and bring it back. Each tray connects to them "
                        "through fittings that join when the tray is pushed in and seal "
                        "themselves when it is pulled out. So a tray can be removed "
                        "for repair without emptying the pipes. It is the "
                        "liquid-cooling version of swapping a part while the machine "
                        "keeps running."
                    ),
                    expert=(
                        "Supply and return manifolds running the rack's height from the "
                        "CDU to every tray. Blind-mate quick-disconnects let a tray be "
                        "pulled without draining the loop."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="GPUs per rack", value="72 NVIDIA Blackwell (one NVLink domain)"),
        Stat(label="CPUs per rack", value="36 NVIDIA Grace (72-core Arm)"),
        Stat(label="Compute trays", value="18 (2× GB200 superchip each)"),
        Stat(label="NVLink switch trays", value="9 — 1.8 TB/s per GPU, ~130 TB/s total"),
        Stat(label="Pooled GPU memory", value="Up to 13.4 TB HBM3e across the domain (NVIDIA)"),
        Stat(label="Power", value="~120 kW per rack (reported, illustrative) via 33 kW shelves + DC busbar"),
        Stat(label="Cooling", value="Direct liquid — in-rack CDU + manifolds"),
        Stat(label="Scale-out", value="InfiniBand or Spectrum-X Ethernet, rack to rack"),
    ],
    photo=RACK_ILLO,
    sources=[
        SourceLink(
            label="Dell PowerEdge XE9712 (Dell AI Factory with NVIDIA)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe9712",
        ),
        SourceLink(
            label="Dell PowerEdge XE9712 specification sheet (April 2026) — sled, IR9048 rack, 33 kW power shelves, BMC",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9712-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell announcement — XE9712 with GB200 NVL72 and the IR7000 rack (OCP Summit, October 2024)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~10~dell-servers-storage-at-ocp.htm",
        ),
        SourceLink(
            label="NVIDIA GB200 NVL72 product page",
            url="https://www.nvidia.com/en-us/data-center/gb200-nvl72/",
        ),
        SourceLink(
            label="NVIDIA GB300 NVL72 product page (Blackwell Ultra, 20 TB HBM3e)",
            url="https://www.nvidia.com/en-us/data-center/gb300-nvl72/",
        ),
        SourceLink(
            label="Dell PowerCool — rack-mount CDU (up to 160 kW) and enclosed rear-door heat exchanger",
            url="https://www.dell.com/en-us/shop/data-center-servers/sf/poweredge-power-cooling-servers",
        ),
        SourceLink(
            label="Dell and CoreWeave — CoreWeave named first to receive XE9712 GB200 NVL72 racks (December 2024)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~12~dell-cw-customer-announce.htm",
        ),
        SourceLink(
            label="Dell Integrated Rack Scalable Systems (IRSS)",
            url="https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/integrated-rack-scalable-systems",
        ),
    ],
)
