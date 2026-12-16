"""Server anatomy: a PowerEdge XE8640 seen from above, front at the left.

Layout is data. **The positions are stylized**: no Dell drawing was read for
them. What the drawing has to get right is topological, and the tests pin it:
each GPU has its own loop and pump to one radiator, the radiator sits in the
air stream in front of the fans, and the facility water pipe is outside the
chassis with nothing connected to it.
"""

from __future__ import annotations

from twinkit.flow import FlowPath

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

SOURCES = [
    SourceLink(label="Dell, PowerEdge XE8640 US product page (stored copy of "
                     "2026-09-30, figures as recorded in DCI-192; not re-opened "
                     "by this twin)", url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe8640"),
    SourceLink(label="Dell, XE8640 Technical Guide Rev. A05, December 2024 "
                     "(not opened by this twin: HTTP 403; figures as recorded "
                     "in DCI-192)", url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe8640-technical-guide.pdf"),
    SourceLink(label="Dell, XE8640 Technical Guide Rev. A00, reseller mirror "
                     "(opened 2026-12-11)", url="https://cdn.accentuate.io/8883230343480/8161139785813/dell-poweredge-xe8640-technical-guide-v1701453462556.pdf"),
    SourceLink(label="Dell, XE8640 Installation and Service Manual, ManualsLib "
                     "mirror, pages 22 and 27 (read as a summary of the pages, "
                     "2026-12-11)", url="https://www.manualslib.com/manual/3120855/Dell-Poweredge-Xe8640.html"),
    SourceLink(label="NVIDIA Technical Blog, Introducing NVIDIA HGX H100 (read "
                     "as a summary, 2026-12-11)", url="https://developer.nvidia.com/blog/introducing-nvidia-hgx-h100-an-accelerated-server-platform-for-ai-and-high-performance-computing/"),
]


def _gpu(g: str, x: float, y: float) -> ServerRegion:
    n = g[1]
    return ServerRegion(
        id=f"gpu-{g}", kind="gpu", label=f"H100 {n}", x=x, y=y, w=15, h=17,
        description=L(
            standard=(
                f"H100 number {n} of four: an 80 GB SXM module on the HGX "
                "board, drawing up to 700 W, under a liquid cold plate. SXM "
                "is the bolted-down module form, with no card edge. NVLink "
                "joins it directly to each of the other three."
            ),
            novice=(
                f"This is graphics chip number {n} of four, the kind used to "
                "train artificial intelligence. It can turn 700 watts of "
                "electricity into heat. A flat metal block with liquid flowing "
                "through it, called a cold plate, sits on top and takes that "
                "heat away. A fast direct link joins it to each of the other "
                "three chips."
            ),
            expert=f"H100 {n}: 700 W SXM, cold plate, direct NVLink to three.",
        ),
    )


def _pump(g: str, x: float, y: float) -> ServerRegion:
    return ServerRegion(
        id=f"pump-{g}", kind="pump", label="Pump", x=x, y=y, w=9, h=5,
        description=L(
            standard=(
                "A pump in this GPU's closed loop. One pump per GPU is this "
                "twin's assumption: Dell states no pump count. Dell's manual "
                "says one failed pump sends the fans to full and a second "
                "shuts the server down."
            ),
            novice=(
                "A small pump that keeps liquid moving round this chip's "
                "sealed loop. We draw one for each chip, but that is our own "
                "guess, because Dell does not say how many there are. Dell's "
                "manual says the server keeps going if one pump stops and "
                "turns itself off if a second one does."
            ),
            expert="Loop pump (count assumed). 1 failed: fans full; 2: shutdown.",
        ),
    )


def _region(id_: str, kind: str, label: str, x: float, y: float, w: float,
            h: float, description: str) -> ServerRegion:
    return ServerRegion(id=id_, kind=kind, label=label, x=x, y=y, w=w, h=h,
                        description=description)


_REGIONS = [
    _region("drive-bay", "storage", "NVMe bay", 2, 3, 8, 50, L(
        standard=(
            "Up to eight 2.5-inch NVMe drives at the front, where training "
            "data is staged; the technical guide also lists an E3.S option."
        ),
        novice=(
            "The front of the server holds up to eight fast storage drives. "
            "The information the chips learn from is kept here, close to "
            "them, while a job runs."
        ),
        expert="8 x 2.5-inch NVMe (E3.S option per guide).",
    )),
    _region("radiator", "radiator", "Radiator", 12, 3, 6, 50, L(
        standard=(
            "Where the closed loops end. The liquid gives its heat to fins "
            "here and the air takes it. It is inside the chassis, in front of "
            "the fans, so nothing about it reaches the building."
        ),
        novice=(
            "This works like the radiator of a car. The warm liquid from the "
            "chips flows through many thin metal fins, and the air blowing "
            "through them carries the heat away. It is inside the server, so "
            "the heat ends up in the room's air."
        ),
        expert="In-chassis liquid-to-air exchanger; the LAAC loops end here.",
    )),
    _region("front-fans", "fan", "Front fans", 20, 3, 6, 50, L(
        standard=(
            "Up to five high-performance fans at the front, there for GPU "
            "cooling: they pull air through the radiator. The twin allows for "
            "one failed fan, as Dell's N+1 statement does."
        ),
        novice=(
            "A row of strong fans near the front. Their main job is to pull "
            "air through the radiator so it can take the heat from the "
            "liquid. There is a spare, so one can fail without trouble."
        ),
        expert="Up to 5 HPR Gold front fans (80 mm); N+1.",
    )),
    _gpu("g1", 30, 3), _gpu("g2", 49, 3), _gpu("g3", 30, 29), _gpu("g4", 49, 29),
    _pump("g1", 33, 21), _pump("g2", 52, 21), _pump("g3", 33, 47), _pump("g4", 52, 47),
    _region("mid-fans", "fan", "Mid fans", 66, 3, 5, 50, L(
        standard=(
            "Up to six 60 mm fans in the mid tray, moving air across the "
            "processors and memory and out of the back."
        ),
        novice=(
            "A second row of fans in the middle of the server. They push air "
            "over the main processors and the memory and out of the back."
        ),
        expert="Up to 6 mid-tray 60 mm fans.",
    )),
    _region("host-cpus", "compute", "2 x Xeon", 73, 3, 11, 24, L(
        standard=(
            "Two Intel Xeon Scalable processors, up to 350 W each, cooled by "
            "air with no liquid. The product page lists 4th Gen with up to 56 "
            "cores; the technical guide Rev. A05 adds 5th Gen."
        ),
        novice=(
            "The server's two ordinary main processors. They run the "
            "operating system and feed the graphics chips. They are cooled "
            "only by air from the fans. Dell's two documents differ on which "
            "generations of processor can be fitted."
        ),
        expert="2 x Xeon Scalable, up to 350 W, air-cooled. Gen list conflicts.",
    )),
    _region("dimms", "memory", "DDR5", 73, 29, 11, 24, L(
        standard=(
            "32 DDR5 RDIMM slots. Dell's product page gives 4 TB as the "
            "maximum with 4th Gen processors; its technical guide gives 6 TB."
        ),
        novice=(
            "The server's main memory, in 32 slots. Dell's own documents "
            "disagree about the most it can hold: one says 4 terabytes and "
            "another says 6."
        ),
        expert="32 RDIMM slots; 4 TB (page) vs 6 TB (guide), unresolved.",
    )),
    _region("pcie-nics", "network", "PCIe Gen5", 86, 3, 12, 24, L(
        standard=(
            "Up to four PCIe Gen5 x16 full-height half-length slots, two per "
            "processor, for network cards that carry traffic to other servers."
        ),
        novice=(
            "Up to four slots for network cards. These carry information to "
            "and from other servers over cables at the back."
        ),
        expert="4 x PCIe Gen5 x16 FHHL, 2 per CPU.",
    )),
    _region("idrac", "management", "iDRAC", 86, 29, 12, 9, L(
        standard=(
            "The management controller, awake on standby power. It logs pump "
            "and leak faults and drives the fans."
        ),
        novice=(
            "A small always-on computer that looks after the big one. It "
            "keeps a record of faults, such as a stopped pump or a leak."
        ),
        expert="iDRAC: standby-powered; logs pump and leak faults.",
    )),
    _region("psu-bank", "power", "4 x PSU", 86, 40, 12, 13, L(
        standard=(
            "Four 2,800 W Titanium power supplies in 3+1: 8,400 W usable. "
            "They need 200 to 240 V. Dell also lists a 2+2 arrangement and, "
            "in the later guide, 3,200 W units for 277 V."
        ),
        novice=(
            "Four power supplies turn wall electricity into what the parts "
            "need. Three can carry the server and the fourth is a spare. "
            "They need the higher-voltage power found in data centres."
        ),
        expert="4 x 2,800 W Titanium, 3+1 (8.4 kW) or 2+2 (5.6 kW).",
    )),
    _region("facility-water", "external", "Facility water: not connected", 26, 59, 44, 5, L(
        standard=(
            "The pipes a rack cooled by building water would connect to. This "
            "server has no connection to them: Dell states that no facility "
            "water is required."
        ),
        novice=(
            "Some servers are cooled by water piped in from the building. "
            "This one is not. The pipe is drawn crossed out to show that "
            "nothing connects here."
        ),
        expert="No facility water connection. facilityWaterWatts == 0.",
    )),
]

_BY_ID = {r.id: r for r in _REGIONS}


def _loop(g: str) -> FlowPath:
    gpu, pump, radiator = _BY_ID[f"gpu-{g}"], _BY_ID[f"pump-{g}"], _BY_ID["radiator"]
    x = gpu.x + gpu.w / 2
    y = pump.y + pump.h / 2
    return FlowPath(
        id=f"loop-{g}", kind="coolant", label="Heat in the closed loops",
        rate_field="liquid_loop_watts", unit="W",
        points=[(x, gpu.y + gpu.h / 2), (x, y), (radiator.x + radiator.w / 2, y)],
    )


ANATOMY = ServerAnatomy(
    id="poweredge-xe8640",
    name="PowerEdge XE8640 · 4-GPU server, liquid inside, air out",
    vendor="Dell",
    form_factor="4U rack server",
    generation="16th generation PowerEdge",
    year=2023,
    width=100,
    height=66,
    regions=_REGIONS,
    flow_paths=[_loop(g) for g in ("g1", "g2", "g3", "g4")],
    stats=[
        Stat(label="GPUs", value="4 x NVIDIA HGX H100 80 GB, 700 W SXM"),
        Stat(label="GPU cooling", value="Liquid-assisted air cooling; no facility water"),
        Stat(label="Power", value="4 x 2,800 W Titanium, 3+1: 8,400 W usable"),
        Stat(label="Host", value="2 x Xeon Scalable, up to 350 W each, 32 DDR5 slots"),
        Stat(label="Memory maximum", value="4 TB (product page) or 6 TB (guide): unresolved"),
        Stat(label="Inlet", value="10 to 35 °C to 900 m, then 1 °C lower per 300 m"),
        Stat(label="Size", value="4U, 174.3 x 481.91 x 865.54 mm, 61.4 kg"),
    ],
    sources=SOURCES,
    overview=L(
        novice=(
            "This is a server with four powerful chips for artificial "
            "intelligence. It is sold as having liquid cooling, and it does: "
            "liquid carries heat away from the four chips. But the liquid "
            "never leaves the box. It takes the heat a short way, to a "
            "radiator inside the server, and fans blow that heat out of the "
            "back as warm air. So the room has to cool all of it, just as for "
            "a server with no liquid at all. The server needs no water pipes. "
            "The drawing shows it from above with the front on the left. The "
            "positions are simplified."
        ),
        plain=(
            "The XE8640 holds four H100 GPUs in 4U. Its GPUs are cooled by "
            "liquid in sealed loops inside the chassis, and everything it "
            "uses in power still leaves as warm air. It needs no facility "
            "water. The top-down drawing is stylized."
        ),
        standard=(
            "The PowerEdge XE8640 is a 4U, two-socket server with an NVIDIA "
            "HGX H100 four-GPU board. Dell cools the processors with air and "
            "the GPUs with liquid-assisted air cooling: closed loops to a "
            "radiator in front of the fans, no facility water. Its one idea "
            "is liquid inside, air out: the loops move 2,800 W of GPU heat a "
            "few centimetres, and the room still removes every watt as air. "
            "The drawing is a top-down view with the front on the left; the "
            "positions are stylized, and the pump count is an assumption."
        ),
        technical=(
            "4U 2S, HGX H100 4-GPU, LAAC. Ledger per step: liquidLoopWatts == "
            "gpuWatts, airWatts == itWatts, facilityWaterWatts == 0. Layout "
            "stylized; pump count assumed."
        ),
        expert="4-GPU H100, LAAC, all heat to air. Layout stylized.",
    ),
)


POWERON_INTRO_TITLE = L(
    novice="A liquid-cooled server that needs no water",
    plain="Liquid inside, air out",
    standard="Liquid inside, air out: a four-GPU server powers on",
    technical="XE8640 power-on: LAAC loops and the heat ledger",
    expert="XE8640 power-on",
)

POWERON_INTRO = L(
    novice=(
        "Switch this server on and watch where its heat goes. The fans and "
        "small pumps start first, then the two main processors, then four "
        "large chips for artificial intelligence. Liquid picks the heat up "
        "from those four chips, but only carries it as far as a radiator "
        "inside the box. From there it leaves as warm air. Keep an eye on two "
        "counters: air out always equals the power going in, and building "
        "water stays at zero."
    ),
    plain=(
        "Play the power-on. Fans and pumps start, the host boots, the four "
        "GPUs wake and go to load. The liquid loops carry GPU heat to a "
        "radiator inside the box. Air out equals power in on every step, and "
        "facility water is zero."
    ),
    standard=(
        "A server sold as liquid-cooled can still put its whole load into the "
        "hot aisle. Play the XE8640's power-on: supplies, fans and loop "
        "pumps, the host, then four H100s going to 700 W each. The GPU heat "
        "takes a detour through closed loops; every watt then leaves as air. "
        "The pump-out scenario shows what a failed pump does."
    ),
    technical=(
        "Power-on to full load with a per-step heat ledger; scenario "
        "pump-out stops one pump, then a second. Altitude moves the inlet "
        "limit and the air volume needed."
    ),
    expert="Power-on, heat ledger, pump-out. Altitude: inlet limit, CFM.",
)
