"""Rack-anatomy data: an IR7000 rack of PowerEdge M9825 sleds, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: favor a correct mental model over exact rack millimetres (project
scope guardrail).

The view is a front elevation of one rack, drawn as a power and cooling
circuit. The power shelves and rack management run across the top; a supply
manifold runs down the left and a return manifold down the right, with the
rear-door heat exchanger drawn as a strip beyond it; between the manifolds,
four enclosures (of the 36 this twin's rack holds) each carry two sleds side
by side; the coolant plant sits at the bottom. Two geometry lessons, both
pinned by tests. First, what is missing: there is no GPU anywhere in the
drawing, and the processors are the largest heat-producing blocks in it,
because in this machine the heat is CPU heat. Second, where the heat goes:
every processor sits directly on its enclosure's cold-plate branch, and the
memory and I/O blocks sit in an air lane with no branch under them, so the
drawing shows two heat exits and which parts use which.

What is published and what is not. Dell's May 19, 2026 release says the
M9825 is liquid-cooled, uses 6th Gen AMD EPYC processors, and ships in
factory-integrated IR7000 racks. It gives no enclosure layout, no nodes per
rack and no cores per rack. The rack geometry drawn here (a 1OU enclosure
holding two two-socket sleds, 72 nodes per rack) is the published geometry
of the M9825's predecessor, the PowerEdge M7725, carried over as this
twin's working assumption and labeled as such everywhere it appears. So is
the split between cold plates and air: Dell cooled the M7725's processors
with liquid and the rest of the sled with air.
"""

from __future__ import annotations

from .leveling import L
from .models import RackAnatomy, RackRegion, SourceLink, Stat

#: How many of the rack's 36 enclosures the drawing shows.
ENCLOSURES = ["e1", "e2", "e3", "e4"]
SLEDS = ["a", "b"]
ENCLOSURES_PER_RACK = 36           # twin's assumption: the M7725's 72-node rack
NODES_PER_RACK = ENCLOSURES_PER_RACK * len(SLEDS)   # 72
SOCKETS_PER_NODE = 2               # per third-party coverage; see sources
CORES_PER_SOCKET = 256             # AMD: 6th Gen EPYC tops out at 256 cores
CORES_PER_NODE = SOCKETS_PER_NODE * CORES_PER_SOCKET          # 512
CORES_PER_RACK = NODES_PER_RACK * CORES_PER_NODE              # 36,864

#: The predecessor, from Dell's own M7725 material: 72 two-socket nodes of
#: 192-core EPYC 9005 processors, which Dell rounds to 27,000 cores per rack.
M7725_CORES_PER_RACK = 72 * 2 * 192                           # 27,648

_ROW_Y0 = 9.0
_ROW_PITCH = 16.5

_CPU_DESC = L(
    standard=(
        "One 6th Gen AMD EPYC processor, one of two on this sled. AMD's 6th "
        "generation (code name Venice) reaches up to 256 cores in one processor, "
        "so a two-socket sled is up to 512 cores. A cold plate, a metal block "
        "with coolant running through it, sits directly on the processor, and "
        "its heat goes into the cold-plate branch drawn just below. Dell states "
        "the M9825 is liquid-cooled; which processor models it offers and their "
        "power ratings are not published, so the wattage in this twin is "
        "illustrative. There is no GPU on this sled: the processors are the "
        "hottest thing on it."
    ),
    novice=(
        "One of the two processors on this sled. A sled is a server shaped "
        "like a drawer that slides into the rack. The processor is the "
        "chip that does the computing, and it is divided into cores, each "
        "of which can work on its own task. AMD's sixth generation of its "
        "EPYC server processor, known by the code name Venice, has up to "
        "256 cores in a single chip, so a sled with two of them has up to "
        "512. A cold plate sits directly on top of the processor. That is "
        "a metal block with liquid flowing through it, and it carries the "
        "chip's heat away into the pipe drawn just below. Dell says the "
        "M9825 is cooled by liquid. It has not said which processor models "
        "it offers or how much power they use, so the watts in this twin "
        "are an illustration. This sled has no graphics chip, so the "
        "processors are the hottest parts on it."
    ),
    expert=(
        "One of two 6th Gen AMD EPYC (Venice) sockets, up to 256 cores "
        "each, 512 per sled, under a cold plate on the enclosure's branch. "
        "Dell states the sled is liquid-cooled; SKUs and TDPs are "
        "unpublished, so the wattage here is illustrative. No GPU: the "
        "CPUs dominate the heat."
    ),
)

_MEM_DESC = L(
    standard=(
        "The sled's DDR5 memory. It sits in the air lane, with no cold plate "
        "over it: this twin models the M9825 the way Dell built its predecessor, "
        "the M7725, with liquid on the processors and air on everything else. "
        "Dell has not published whether the M9825 also puts memory under liquid, "
        "or how many memory slots a sled has. The heat it makes stays in air and "
        "is carried to the rear-door heat exchanger at the right."
    ),
    novice=(
        "The sled's memory, the fast working space the processors read "
        "from and write to while they run. It is a type called DDR5. In "
        "this twin the memory has no cold plate. It is cooled by air "
        "blowing over it. That is how Dell built the earlier model, the "
        "M7725: liquid on the processors and air on everything else, and "
        "this twin assumes the M9825 is the same. Dell has not said "
        "whether the M9825 also cools its memory with liquid, or how many "
        "memory slots a sled has. The heat the memory gives off stays in "
        "the air and is carried to the cooling coil on the back door of "
        "the rack, drawn at the right."
    ),
    expert=(
        "DDR5 in the air lane, modelled on the M7725's split: liquid on "
        "the CPUs, air on the rest. Memory cooling and slot count for the "
        "M9825 are unpublished. Its heat goes to the rear-door heat "
        "exchanger."
    ),
)

_IO_DESC = L(
    standard=(
        "The sled's network card, boot drives and iDRAC (integrated Dell Remote "
        "Access Controller, the small always-on management computer on every "
        "PowerEdge; this repo has a whole twin about it). The network card is "
        "the sled's only way to work with the other 71: a CPU-only rack is a "
        "cluster joined by its network. The M9825's slot and drive counts are "
        "not published. These parts sit in the air lane, so their heat goes to "
        "the rear door, not the cold plates."
    ),
    novice=(
        "Three smaller parts of the sled. The network card connects it to "
        "the other sleds. The boot drives hold the software it starts up "
        "from. The iDRAC, short for integrated Dell Remote Access "
        "Controller, is a small computer on every PowerEdge server that "
        "stays on all the time so that staff can watch and control the "
        "server from somewhere else. This repo has a whole twin about it. "
        "The network card matters most here. A rack with no graphics chips "
        "is 72 separate servers, and the network is the only thing that "
        "lets this sled work together with the other 71. Dell has not "
        "published how many card slots or drives the M9825 has. These "
        "parts are cooled by air, so their heat goes to the back door of "
        "the rack and not to the cold plates."
    ),
    expert=(
        "NIC, boot drives and iDRAC. The NIC is the sled's only link to "
        "the other 71 nodes: a CPU-only rack is a network-joined cluster. "
        "Slot and drive counts are unpublished. Air lane, so the heat goes "
        "to the rear door."
    ),
)

_BRANCH_DESC = L(
    standard=(
        "The cold-plate branch for this enclosure: coolant leaves the supply "
        "manifold on the left, runs through the cold plates on all four "
        "processors (two sleds, two processors each), and returns to the return "
        "manifold on the right. In this twin about three quarters of the "
        "enclosure's heat leaves here. A core can only do work if this branch "
        "has flow to carry its heat, which is half of what bounds cores per "
        "rack; the other half is the power shelves at the top."
    ),
    novice=(
        "The pipe that cools this enclosure. An enclosure is a shelf "
        "holding two sleds. Cool liquid comes in from the supply pipe on "
        "the left, flows through the cold plates on all four processors "
        "(two sleds with two processors each), and goes out warm to the "
        "return pipe on the right. In this twin about three quarters of "
        "the enclosure's heat leaves this way. A processor core can only "
        "work if liquid is flowing here to take its heat away. That is one "
        "of the two things that limit how many cores a rack can run. The "
        "other is the power shelves at the top."
    ),
    expert=(
        "The enclosure's cold-plate branch: supply manifold, four cold "
        "plates, return manifold. About three quarters of the enclosure's "
        "heat in this twin. Branch flow is one of the two bounds on cores "
        "per rack; shelf power is the other."
    ),
)


def _row_y(enclosure: str) -> float:
    return _ROW_Y0 + _ROW_PITCH * ENCLOSURES.index(enclosure)


def _enclosure(enclosure: str) -> list[RackRegion]:
    n = ENCLOSURES.index(enclosure) + 1
    y0 = _row_y(enclosure)
    regions: list[RackRegion] = []
    for sled, x0 in zip(SLEDS, (8.0, 49.0)):
        regions += [
            RackRegion(
                id=f"cpu1-{sled}-{enclosure}", kind="cpu",
                label="EPYC · 256 cores",
                x=x0, y=y0, w=18.5, h=6.5, description=_CPU_DESC,
            ),
            RackRegion(
                id=f"cpu2-{sled}-{enclosure}", kind="cpu",
                label="EPYC · 256 cores",
                x=x0 + 19.5, y=y0, w=18.5, h=6.5, description=_CPU_DESC,
            ),
        ]
    regions.append(
        RackRegion(
            id=f"branch-{enclosure}", kind="coldplate",
            label=f"Cold-plate branch · enclosure {n} of {ENCLOSURES_PER_RACK}",
            x=7, y=y0 + 7, w=80, h=3.5, description=_BRANCH_DESC,
        )
    )
    for sled, x0 in zip(SLEDS, (8.0, 49.0)):
        regions += [
            RackRegion(
                id=f"mem-{sled}-{enclosure}", kind="memory",
                label=f"Sled {sled.upper()} · DDR5 memory",
                x=x0, y=y0 + 11, w=25, h=4, description=_MEM_DESC,
            ),
            RackRegion(
                id=f"io-{sled}-{enclosure}", kind="io",
                label="NIC · iDRAC",
                x=x0 + 26, y=y0 + 11, w=12, h=4, description=_IO_DESC,
            ),
        ]
    return regions


def enclosure_regions(enclosure: str) -> list[str]:
    """Every region id belonging to one enclosure, in drawing order."""
    return [r.id for r in _enclosure(enclosure)]


_BOTTOM = _ROW_Y0 + _ROW_PITCH * len(ENCLOSURES)  # 75.0

ANATOMY = RackAnatomy(
    id="m9825",
    name="PowerEdge M9825 · CPU-only sleds in an IR7000 rack",
    vendor="Dell Technologies + AMD",
    form_factor="Liquid-cooled compute sleds in a factory-integrated IR7000 rack (enclosure layout not published)",
    generation="18th-generation PowerEdge, 6th Gen AMD EPYC; announced May 19, 2026, availability stated as 2H 2026",
    year=2026,
    width=100,
    height=86,
    overview=L(
        novice=(
            "This is a rack, a cabinet about the size of a large wardrobe, "
            "filled with computers that have no graphics chips at all. Most "
            "of the liquid-cooled machines you hear about are built around "
            "graphics processors for AI. This one is built around ordinary "
            "processors, the same kind of chip that runs a laptop, only far "
            "larger: each one has up to 256 cores, and a core is one "
            "independent worker that can run a program. Dell's aim is to "
            "pack as many cores as possible into one rack. Two things limit "
            "how many. Every core needs electricity, which comes from the "
            "power shelves at the top of the picture. And every core turns "
            "that electricity into heat, which has to be carried away: the "
            "processors are cooled by liquid flowing through metal plates "
            "pressed onto them, fed from the pipe on the left and drained by "
            "the pipe on the right. So the number of cores a rack can run is "
            "whatever its power and its plumbing can both pay for. Dell "
            "announced this machine in May 2026 and said it would be "
            "available in the second half of 2026. Dell has not published "
            "how many of these computers fit in a rack, so this model "
            "borrows the layout of the previous version, and says so "
            "wherever it matters."
        ),
        plain=(
            "The PowerEdge M9825 is Dell's liquid-cooled compute sled with "
            "no GPUs: two AMD EPYC processors of the 6th generation, each "
            "with up to 256 cores, built to be packed tightly into Dell's "
            "IR7000 rack. The point is cores per rack. A core is only "
            "useful if the rack can power it and cool it, so the drawing is "
            "the rack as those two supplies: power shelves across the top, "
            "a coolant supply pipe down the left, a return pipe down the "
            "right, and the coolant plant at the bottom. Each processor "
            "sits on a cold plate, a metal block with coolant running "
            "through it. The memory and network parts are cooled by air in "
            "this model, and that air gives up its heat at the rear door. "
            "Dell announced the M9825 on May 19, 2026 with availability in "
            "the second half of 2026, and has not published how many sleds "
            "a rack holds. This twin assumes the 72 two-socket nodes Dell "
            "published for the previous model, the M7725, which works out "
            "to 36,864 cores per rack. That figure is this twin's "
            "arithmetic, not Dell's."
        ),
        standard=(
            "The PowerEdge M9825 is Dell's liquid-cooled, CPU-only compute "
            "sled for the IR7000, Dell's 21-inch Open Rack v3 (ORv3) rack: "
            "6th Gen AMD EPYC processors (AMD's Venice generation, up to "
            "256 cores per processor), delivered in factory-integrated "
            "racks. Dell announced it on May 19, 2026 and said it would be "
            "available in the second half of 2026. Every other liquid-cooled "
            "compute twin in this repo is a GPU machine. Here the heat is "
            "CPU heat, and the number that matters is cores per rack. A "
            "core is online only if the rack can pay for it twice: in watts "
            "from the power shelves across the top of the drawing, and in "
            "coolant through the cold-plate branch under its processor. The "
            "trace counts cores online against the cores the rack's slots, "
            "shelves and flow can carry, and closes a heat ledger on every "
            "step: heat into the cold plates plus heat left in air equals "
            "the electrical load, exactly. Dell has not published the "
            "M9825's enclosure layout, nodes per rack or cores per rack. "
            "This twin carries over its predecessor's published geometry, "
            "the M7725's 1OU enclosure of two two-socket nodes at 72 nodes "
            "per rack, which gives 72 × 2 × 256 = 36,864 cores against the "
            "M7725's 27,000 (Dell's figure). The 36,864 is this twin's "
            "arithmetic, and so is the M7725-style split between liquid on "
            "the processors and air on the rest."
        ),
        technical=(
            "Liquid-cooled CPU-only sled, 6th Gen AMD EPYC (Venice, up to "
            "256 cores/socket), factory-integrated IR7000 (21-inch ORv3, "
            "33 kW shelves, up to 480 kW per Dell). Announced 2026-05-19, "
            "availability 2H 2026 (Dell). Unpublished: enclosure layout, "
            "nodes and cores per rack, DIMM count, per-node power. Modeled "
            "on M7725 geometry: 36 × 1OU enclosures, 72 two-socket nodes, "
            "36,864 cores (twin arithmetic; M7725: 27K per Dell). Phase "
            "order off, fill, verify, power, wave, post, boot, fabric, "
            "load, steady. Asserted every step: liquidWatts + airWatts == "
            "itWatts exactly, liquid is CPU heat only; itWatts <= N+1 "
            "shelf capacity; coresOnline <= coresSupported = "
            "min(slots, watts, coolant) × 512. Memory training holds the "
            "max dwell. Illustrative ~108 kW at full load, ~73% to plates."
        ),
        expert=(
            "CPU-only DLC sled, 2S Venice, IR7000. No published nodes/rack; "
            "modeled at 72 (M7725 geometry): 36,864 cores, ~108 kW "
            "illustrative. liquid + air = IT exactly; cores <= "
            "min(slots, shelf W, coolant). Announced; 2H 2026 per Dell."
        ),
    ),
    regions=[
        RackRegion(
            id="power-shelves", kind="power", label="Power shelves + busbar",
            x=7, y=1, w=56, h=6,
            description=L(
                standard=(
                    "The rack's power shelves and DC busbar. Each IR7000 shelf "
                    "holds six 5,500 W supplies, 33 kW in all (Dell's M7725 "
                    "specification), and feeds a busbar, a metal bar down the "
                    "back of the rack that every sled clips onto. This is the "
                    "first of the two budgets that bound cores per rack. This "
                    "twin's rack carries five shelves and holds one in reserve "
                    "(N+1), so 132 kW is usable against an illustrative full "
                    "load of about 108 kW. Take one shelf away and the same "
                    "rack can no longer power every core; the engine's "
                    "cores_supported function and its tests show that case. "
                    "The shelves' own conversion losses sit outside the heat "
                    "ledger, which counts the load delivered to the sleds."
                ),
                novice=(
                    "Where the rack gets its electricity. The sleds have "
                    "no power supplies of their own. Shelves at the top of "
                    "the rack hold the supplies, and they feed a busbar, a "
                    "thick metal bar running down the back of the rack "
                    "that every sled clips onto. Each shelf holds six "
                    "supplies of 5,500 watts, which is 33 kilowatts for "
                    "the shelf. That figure is from Dell's specification "
                    "for the earlier M7725. Power is the first of the two "
                    "things that limit how many cores a rack can run. The "
                    "rack in this twin has five shelves and keeps one as a "
                    "spare in case another fails, so four shelves, 132 kW, "
                    "are counted on. The rack's full load, an illustrative "
                    "figure, is about 108 kW. Take one shelf away and the "
                    "same rack can no longer power every core. The twin's "
                    "engine has a function, cores_supported, and tests "
                    "that show that case. The shelves waste a little "
                    "energy as heat when they convert power. That loss is "
                    "left out of the twin's heat count, which covers only "
                    "the power delivered to the sleds."
                ),
                expert=(
                    "Power shelves and DC busbar. Each IR7000 shelf is six "
                    "5,500 W supplies, 33 kW (Dell's M7725 specification). "
                    "Five fitted, N+1, so 132 kW usable against an "
                    "illustrative full load of about 108 kW; with four the "
                    "rack cannot power every core (see cores_supported and "
                    "its tests). Shelf conversion loss is outside the heat "
                    "ledger."
                ),
            ),
        ),
        RackRegion(
            id="rack-mgmt", kind="management", label="Rack management",
            x=65, y=1, w=28, h=6,
            description=L(
                standard=(
                    "Rack management: the controller that talks to every sled's "
                    "iDRAC and to the coolant plant. It wakes on standby power, "
                    "watches flow and leak sensing, and releases sleds for "
                    "power in waves so the shelves never see all 72 nodes "
                    "switch on at once. Its rule in this twin is the twin's "
                    "idea stated as policy: no sled is released unless the "
                    "shelves have the watts and its branch has the flow. Dell "
                    "has not published the M9825's power sequencing; the "
                    "two-wave release is this twin's model."
                ),
                novice=(
                    "The rack's controller. It is a small computer that "
                    "talks to the management chip on every sled, the "
                    "iDRAC, and to the equipment that pumps the cooling "
                    "liquid. It starts on a trickle of standby power "
                    "before anything else is on. It watches the flow of "
                    "liquid and the leak sensors. And it lets the sleds "
                    "switch on in groups, so that the power shelves never "
                    "have all 72 servers start at the same instant. Its "
                    "rule in this twin is the twin's main idea written as "
                    "a rule: no sled is allowed to power on unless the "
                    "shelves have enough watts for it and its pipe has "
                    "liquid flowing. Dell has not published how the M9825 "
                    "actually orders its power-on. Releasing the sleds in "
                    "two groups is this twin's own model."
                ),
                expert=(
                    "Rack management: talks to every iDRAC and the coolant "
                    "plant, wakes on standby power, monitors flow and leak "
                    "sensing, and releases sleds in waves. Its rule: no "
                    "release without shelf watts and branch flow. The "
                    "M9825's sequencing is unpublished; the two-wave "
                    "release is this twin's model."
                ),
            ),
        ),
        RackRegion(
            id="supply-manifold", kind="manifold", label="Supply manifold",
            x=1, y=_ROW_Y0, w=4.5, h=_BOTTOM - _ROW_Y0,
            description=L(
                standard=(
                    "The supply manifold: cool coolant from the coolant "
                    "distribution unit runs up the left of the rack and feeds "
                    "every enclosure's cold-plate branch in parallel through "
                    "quick disconnects (couplings that seal both sides when a "
                    "sled is pulled). Parallel feed means every enclosure gets "
                    "coolant at the same supply temperature."
                ),
                novice=(
                    "The supply pipe. Cool liquid arrives from the pumping "
                    "unit at the bottom of the rack, called the coolant "
                    "distribution unit, and runs up the left side. From "
                    "there it feeds every enclosure's cooling pipe side by "
                    "side. Each connection is a quick disconnect, a "
                    "coupling that seals itself on both sides when a sled "
                    "is pulled out, so nothing spills. Feeding the "
                    "enclosures side by side, and not one after another, "
                    "means every one of them gets liquid at the same cool "
                    "temperature."
                ),
                expert=(
                    "Supply manifold: CDU coolant up the left of the rack, "
                    "feeding every enclosure's cold-plate branch in "
                    "parallel through quick disconnects, so every branch "
                    "sees the same supply temperature."
                ),
            ),
        ),
        RackRegion(
            id="return-manifold", kind="manifold", label="Return manifold",
            x=88.5, y=_ROW_Y0, w=4.5, h=_BOTTOM - _ROW_Y0,
            description=L(
                standard=(
                    "The return manifold: warm coolant from every branch "
                    "collects here and runs back to the coolant distribution "
                    "unit. In this twin it carries the processors' heat, about "
                    "three quarters of the rack's total at full load. Measure "
                    "its flow and temperature rise and you have measured the "
                    "CPU heat of the whole rack."
                ),
                novice=(
                    "The return pipe. Warm liquid from every enclosure's "
                    "cooling pipe collects here and flows back down to the "
                    "pumping unit. In this twin it carries the heat of the "
                    "processors, about three quarters of all the heat the "
                    "rack makes when it is working flat out. That makes it "
                    "a good place to measure. If you know how much liquid "
                    "flows through this pipe and how much warmer it is "
                    "than when it went in, you know the heat given off by "
                    "every processor in the rack."
                ),
                expert=(
                    "Return manifold: warm coolant from every branch back "
                    "to the CDU. It carries the CPU heat, about three "
                    "quarters of the rack's total at full load; flow times "
                    "temperature rise here is the rack's CPU heat."
                ),
            ),
        ),
        RackRegion(
            id="rear-door", kind="door", label="Rear-door heat exchanger",
            x=94.5, y=_ROW_Y0, w=4.5, h=_BOTTOM - _ROW_Y0,
            description=L(
                standard=(
                    "The rear-door heat exchanger: a water-cooled coil across "
                    "the back of the rack. Air that has passed over the memory "
                    "and I/O parts gives its heat to water here before it "
                    "returns to the room. It is drawn as a strip at the right "
                    "because a front elevation cannot show the back of the "
                    "rack. Dell describes the IR7000 as able to capture nearly "
                    "100% of the heat it creates; this twin's ledger says only "
                    "how much heat stays in air, and sends that amount here. "
                    "Whether an M9825 rack needs a rear door at all depends on "
                    "how much of the sled Dell has put under liquid, which is "
                    "not published."
                ),
                novice=(
                    "A cooling coil that covers the back door of the rack, "
                    "with water running through it. Air that has blown "
                    "over the memory and the other air-cooled parts is "
                    "warm. As it passes through this coil it gives its "
                    "heat to the water, so the air goes back into the room "
                    "cool. It is drawn as a strip on the right because a "
                    "picture of the front of a rack cannot show its back. "
                    "Dell describes this rack, the IR7000, as able to "
                    "capture nearly 100% of the heat it creates. This "
                    "twin's count says only how much heat ends up in air, "
                    "and sends that amount here. Whether an M9825 rack "
                    "needs a cooling door at all depends on how much of "
                    "the sled Dell cools with liquid, and Dell has not "
                    "published that."
                ),
                expert=(
                    "Rear-door heat exchanger: a water coil that takes the "
                    "air-lane heat before the air returns to the room. "
                    "Drawn as a strip because a front elevation cannot "
                    "show the rear. Dell says the IR7000 can capture "
                    "nearly 100% of its heat; this ledger only books the "
                    "air-side share here. Whether the M9825 needs a rear "
                    "door depends on its unpublished liquid coverage."
                ),
            ),
        ),
        *[r for e in ENCLOSURES for r in _enclosure(e)],
        RackRegion(
            id="cdu", kind="cdu", label="Coolant distribution (CDU)",
            x=7, y=_BOTTOM + 1.5, w=50, h=8,
            description=L(
                standard=(
                    "The coolant distribution unit: pumps that push the rack's "
                    "coolant around the loop and a liquid-to-liquid heat "
                    "exchanger that hands the heat to facility water without "
                    "the two mixing. Its flow is the second of the two budgets "
                    "that bound cores per rack: at a fixed flow, more processor "
                    "heat means a larger temperature rise across the rack, and "
                    "the rise has a limit. Whether an M9825 rack uses an "
                    "in-rack or an in-row unit is a site choice; it is drawn "
                    "here as the rack's plant (the IR7000 and PhysicsCDU twins "
                    "are this machine's story)."
                ),
                novice=(
                    "The coolant distribution unit, the heart of the "
                    "rack's liquid cooling. It has pumps that push the "
                    "cooling liquid around the rack, and a heat exchanger, "
                    "a device that lets the rack's warm liquid pass its "
                    "heat to the building's water without the two liquids "
                    "ever mixing. How much liquid it can pump is the "
                    "second of the two things that limit how many cores a "
                    "rack can run. With a fixed amount of liquid flowing, "
                    "more heat from the processors means the liquid comes "
                    "back hotter, and there is a limit to how hot it is "
                    "allowed to get. Some sites put this unit inside the "
                    "rack and some put one at the end of a row to serve "
                    "several racks. It is drawn here as part of the rack. "
                    "The IR7000 and PhysicsCDU twins in this repo tell "
                    "this machine's own story."
                ),
                expert=(
                    "The CDU: pumps plus a liquid-to-liquid heat exchanger "
                    "to facility water. Its flow is the second bound on "
                    "cores per rack: at fixed flow, more CPU heat means a "
                    "larger delta-T, and delta-T is capped. In-rack or "
                    "in-row is a site choice. See the IR7000 and "
                    "PhysicsCDU twins."
                ),
            ),
        ),
        RackRegion(
            id="facility-water", kind="facility", label="Facility water",
            x=59, y=_BOTTOM + 1.5, w=40, h=8,
            description=L(
                standard=(
                    "The building's water loop, where the heat finally leaves, "
                    "from both exits: the cold plates by way of the coolant "
                    "distribution unit, and the air lane by way of the rear "
                    "door. Direct liquid cooling can run with warm facility "
                    "water, so a site can often reject this heat without "
                    "chillers."
                ),
                novice=(
                    "The building's own water pipes, and the last stop for "
                    "the heat. Heat reaches this water by two routes. The "
                    "processors' heat comes from the cold plates by way of "
                    "the pumping unit. The heat of the air-cooled parts "
                    "comes by way of the coil on the back door. Cooling a "
                    "chip with liquid directly works even when the "
                    "building's water is fairly warm, so a site can often "
                    "get rid of this heat without chillers, the large "
                    "refrigeration machines that many data centres rely "
                    "on."
                ),
                expert=(
                    "Facility water: the final sink for both exits, cold "
                    "plates via the CDU and the air lane via the rear "
                    "door. DLC tolerates warm facility water, so heat "
                    "rejection can often run without chillers."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Processors", value="6th Gen AMD EPYC (Dell); up to 256 cores per processor (AMD)"),
        Stat(label="Sockets per sled", value="2, per third-party coverage; not in Dell's release"),
        Stat(label="Cooling", value="Liquid-cooled (Dell); which parts beyond the processors, not published"),
        Stat(label="Rack", value="Factory-integrated IR7000, 21-inch ORv3 (Dell)"),
        Stat(label="Rack capability", value="IR7000: 33 kW power shelves; up to 480 kW per rack for future deployments (Dell)"),
        Stat(label="Nodes per rack", value="Not published. This twin assumes 72, the M7725's published maximum"),
        Stat(label="Cores per rack", value="Not published. 36,864 in this twin (72 × 2 × 256, twin's arithmetic)"),
        Stat(label="Predecessor", value="PowerEdge M7725: 64 or 72 two-socket nodes, 24K–27K cores per IR7000 rack (Dell)"),
        Stat(label="Rack load in this twin", value="About 108 kW at full load (illustrative), about 73% of it into the cold plates"),
        Stat(label="Status", value="Announced May 19, 2026; Dell stated availability in 2H 2026. No Dell spec sheet found when this twin was written (November 2026)"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell press release — Dell Technologies Reimagines the Modern Data Center for the AI Era (May 19, 2026): M9825 liquid-cooled, 6th Gen AMD EPYC, factory-integrated IR7000 racks, available 2H 2026",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~05~dell-technologies-reimagines-the-modern-data-center-for-the-ai-era.htm",
        ),
        SourceLink(
            label="ServeTheHome — Dell Showcases Upcoming EPYC Venice PowerEdge Systems (May 22, 2026): M9825 for high-density liquid-cooled installations in IR7000 racks",
            url="https://www.servethehome.com/dell-showcases-upcoming-epyc-venice-poweredge-systems-adds-new-5-8pb-powerstore-elite/",
        ),
        SourceLink(
            label="StorageReview — Dell Expands PowerStore, PowerEdge, PowerProtect, and Automation Portfolio (May 2026)",
            url="https://www.storagereview.com/news/dell-expands-powerstore-poweredge-powerprotect-and-automation-portfolio-for-ai-era-data-centers",
        ),
        SourceLink(
            label="heise online — Dell PowerEdge: up to 70 percent more performance for data centers (May 2026)",
            url="https://www.heise.de/en/news/Dell-PowerEdge-Up-to-70-percent-more-performance-for-data-centers-11303892.html",
        ),
        SourceLink(
            label="Serverflow — Dell 18th-generation PowerEdge on AMD EPYC Venice (third-party; source of the two-socket and 8 TB per socket figures)",
            url="https://serverflow.ru/blog/novosti/dell-pokazala-servery-poweredge-18-go-pokoleniya-na-baze-amd-epyc-venice-9006/",
        ),
        SourceLink(
            label="Dell press release — Dell servers and storage at OCP (October 2024): M7725 in the IR7000, 64 or 72 two-socket nodes, 24K–27K cores per rack, liquid on CPUs and air for the rest",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~10~dell-servers-storage-at-ocp.htm",
        ),
        SourceLink(
            label="Dell — PowerEdge M7725 specification sheet (IR7000, 1OU enclosure of two nodes, 6 × 5,500 W power shelf)",
            url="https://www.delltechnologies.com/asset/en-ca/products/servers/technical-support/poweredge-m7725-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell — PowerEdge M7725 product page (M7701 1OU chassis, EPYC 9005, iDRAC 10)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-m7725",
        ),
        SourceLink(
            label="TechSpot — AMD unveils 2nm EPYC Venice with 256 cores",
            url="https://www.techspot.com/news/108319-amd-unveils-epyc-venice-256-cores-2nm-process.html",
        ),
    ],
)


# The Power-on page's landing prose. It lives here, beside the anatomy
# overview, so the first paragraph a reader meets is leveled by the same
# mechanism as everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="What it takes to switch on 36,864 processor cores in one rack",
    plain="Bringing up a rack of CPU-only, liquid-cooled sleds",
    standard="What happens when a rack of M9825 sleds comes up",
    technical="M9825 rack bring-up: coolant, shelves, two waves, memory training, cores",
    expert="M9825 rack bring-up trace",
)

POWERON_INTRO = L(
    novice=(
        "This rack has no graphics chips. It is full of ordinary processors, "
        "144 of them, and each has up to 256 cores, the independent workers "
        "that run programs. Before any of those cores can work, the rack has "
        "to be able to pay for them in two ways: with electricity, and with "
        "liquid to carry their heat away. So the start-up goes in that "
        "order. First the cooling pipes fill and are checked. Then the power "
        "shelves switch on. Then the computers are switched on in two "
        "groups, check and tune their memory, which is the slowest step, "
        "and start their operating systems. Only then do the cores count as "
        "online. Watch three things as you play: cores online, which never "
        "rises above what the rack can pay for; the power drawn, which "
        "never rises above what the shelves can supply; and the two heat "
        "counters, which always add up to the power going in."
    ),
    plain=(
        "A rack of CPU-only sleds is worth what its core count says, and "
        "every core has to be paid for twice: in watts and in coolant. The "
        "bring-up follows that logic. The loop fills and every branch is "
        "checked; the power shelves energize; the sleds are released in two "
        "waves; every node runs its firmware and trains its memory, the "
        "longest stage; the operating systems boot and the cores come "
        "online; the network links up and a job takes the rack to full "
        "load. Watch cores online against cores supported, the load against "
        "the shelf capacity, and the heat ledger: liquid plus air equals "
        "the load on every step."
    ),
    standard=(
        "The number this rack exists for is cores online, and a core is "
        "online only if the rack can pay for it twice: in watts from the "
        "power shelves and in coolant through the cold plates. The bring-up "
        "is those two budgets being established and then spent. The loop "
        "fills and every cold-plate branch is checked for leaks and flow; "
        "the shelves energize the busbar; rack management releases the "
        "sleds in two waves; every node runs its firmware and trains its "
        "DDR5 memory, the longest stage in the trace; the operating systems "
        "boot and 36,864 cores come online; the network cards join the "
        "fabric and a job ramps the rack to full load. Three checks hold on "
        "every step: cores online never exceeds cores supported, the load "
        "never exceeds the shelves' N+1 capacity, and heat into the cold "
        "plates plus heat left in air equals the load exactly. The node "
        "count is the M7725's, carried over; wattages, flows and timings "
        "are illustrative."
    ),
    technical=(
        "Bring-up: fill, per-branch verify, shelves (5 × 33 kW, N+1 = "
        "132 kW usable), two-wave sled release (socketsPowered 72 then "
        "144), POST with DDR5 training (max dwell), OS boot (coresOnline "
        "0 to 36,864), fabric, load to ~108 kW (illustrative). Every step: "
        "liquidWatts + airWatts == itWatts; itWatts <= shelfCapacityWatts; "
        "coresOnline <= coresSupported. 72 nodes is M7725 geometry, not a "
        "published M9825 figure."
    ),
    expert=(
        "Coolant, shelves, two waves, POST, boot, fabric, load. "
        "liquid + air = IT; IT <= N+1 shelves; cores <= supported."
    ),
)


# --- Flow paths (future_enhancements/11, adopted under 52) -------------------
# Where the coolant travels on this drawing, for the moving markers on the
# power-on page. The geometry follows the regions above (the drawing is
# stylized, and so are these lines); the rate is never stated here: it is the
# trace's ``flow_lpm``. Every line shares one label because it is one loop:
# the legend gives the rack's flow once and no line claims a share of it.
# A branch runs along the lower edge of its cold-plate row, clear of the label.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_SUPPLY_X = _R["supply-manifold"].x + _R["supply-manifold"].w / 2
_RETURN_X = _R["return-manifold"].x + _R["return-manifold"].w / 2
_MANIFOLD_FOOT = _R["supply-manifold"].y + _R["supply-manifold"].h - 3
_CDU_Y = _R["cdu"].y + 1.5
_GAP_Y = (_R["return-manifold"].y + _R["return-manifold"].h + _R["cdu"].y) / 2
_CDU_IN_X = _R["cdu"].x + _R["cdu"].w - 5
_LOOP = dict(kind="coolant", label="Rack coolant loop", rate_field="flow_lpm", unit="L/min")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="supply", **_LOOP,
        points=[(_R["cdu"].x + 2, _CDU_Y), (_SUPPLY_X, _CDU_Y), (_SUPPLY_X, _MANIFOLD_FOOT)],
    ),
    *[
        FlowPath(
            id=f"flow-{r.id}", **_LOOP,
            points=[
                (_R["supply-manifold"].x + _R["supply-manifold"].w, r.y + r.h),
                (_R["return-manifold"].x, r.y + r.h),
            ],
        )
        for r in ANATOMY.regions if r.kind == "coldplate"
    ],
    FlowPath(
        id="return", **_LOOP,
        points=[
            (_RETURN_X, _MANIFOLD_FOOT),
            (_RETURN_X, _GAP_Y),
            (_CDU_IN_X, _GAP_Y),
            (_CDU_IN_X, _CDU_Y),
        ],
    ),
]})
