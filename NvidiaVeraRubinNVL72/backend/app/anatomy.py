"""The Vera Rubin NVL72 compute tray as data: regions, and the ledger of
every join the drawing stands for.

A stylized 100 x 60 top-down map of one compute tray, front at x = 0. It is
a logical drawing, not a board photo, and NVIDIA has not published the
tray's internal dimensions. What the geometry is made to say:

* the midplane is a strip between the front bays and the rear modules, and
  every module touches it. There is no gap for a cable to cross;
* the only things modules mate to inside the tray are the midplane
  (electrical) and the coolant rail (fluid). A module-to-module join cannot
  be constructed: ``scope_of`` raises;
* the rack's busbar, NVLink spine and coolant manifold are outside the
  tray's outline at the rear, and the scale-out network cabling is outside
  it at the front. Cables exist there, and the drawing shows them.

``CONNECTIONS`` is the ledger. Each entry's ``scope`` and ``join`` are
derived from its two ends. ``join_of`` takes a design, so the same ledger
can be counted as the Vera Rubin tray builds it (``"midplane"``) or as the
same modules would be joined with discrete cables and hoses (``"cabled"``).
That second count is a model of the older style of tray, not a
reconstruction of the Blackwell-generation tray; NVIDIA's own figure for
that tray is 43 cables (Jensen Huang, CES 2026).
"""

from __future__ import annotations

from .leveling import L
from .models import (
    Photo,
    BACKBONE_KINDS,
    OUTSIDE_KINDS,
    Connection,
    SourceLink,
    Stat,
    TrayAnatomy,
    TrayRegion,
)

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_GB200_TRAY_CABLES = Photo(
    url="/photos/gb200-tray-cables-1600.webp",
    caption=(
        "Not a Vera Rubin tray: a GB200 NVL72 compute tray, the generation "
        "before, opened at COMPUTEX 2024. Braided cable bundles run from the "
        "processor boards across the tray. Vera Rubin's midplane replaces "
        "runs like these with a printed circuit board."
    ),
    credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
)
PHOTO_GB200_NVL72_RACK = Photo(
    url="/photos/gb200-nvl72-rack-1280.webp",
    caption=(
        "Not a Vera Rubin rack: a GB200 NVL72 rack, the generation before, "
        "seen from the front. Compute trays sit above and below a block of "
        "NVLink switch trays; a Vera Rubin NVL72 tray slides into a rack of "
        "the same kind and meets its spine, coolant and busbar at the back."
    ),
    credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
)

#: NVIDIA's counts for the rack (developer blog, 2026).
TRAYS_PER_RACK = 18
SWITCH_TRAYS_PER_RACK = 9
GPUS_PER_RACK = 72
CPUS_PER_RACK = 36
#: Per tray, from NVIDIA: two Vera Rubin superchips, eight ConnectX-9
#: SuperNICs and one BlueField-4 DPU in the front bays.
SUPERCHIPS = 2
NICS = 8

# Time model, in whole seconds of hands-on work. The three constants are
# fitted, not measured: they are chosen so the model's totals land on five
# minutes for this tray (NVIDIA's figure) and about 100 minutes for the GB300
# tray it replaces (StorageReview's report of NVIDIA's CES 2026 launch).
# NVIDIA's own written figures for the older tray are "more than 1.5 hours",
# "two hours" and "nearly two hours", and one NVIDIA blog post says the new
# tray takes "one minute". See ``engine.assembly_seconds``.
SEAT_SECONDS = 20    # seat one part against its blind-mate connectors
CABLE_SECONDS = 140  # route, dress and connect one internal cable
HOSE_SECONDS = 95    # fit and clamp one internal hose

_NIC_Y0 = 8.0
_ROW_H = 4.0
_FRONT_X = 16.0
_FRONT_W = 26.0
_MID_X = 42.0
_MID_W = 4.0
_REAR_X = _MID_X + _MID_W
_REAR_W = 34.0

_NIC_DESC = (
    "One of eight NVIDIA ConnectX-9 SuperNICs in the tray's front bays, by "
    "NVIDIA's count. A SuperNIC is a network card built for accelerated "
    "computing: it carries the tray's traffic to other racks over the "
    "scale-out network (Ethernet or InfiniBand). NVIDIA says the front-bay "
    "modules connect to the rest of the tray through the midplane. In the "
    "drawing the module's rear edge touches the midplane, where one "
    "blind-mate connector carries its power, data and management signals. "
    "Its front edge is the tray's faceplate, and the network cable that "
    "plugs in there is a real cable, outside the tray. This is the module "
    "the trace later replaces. One SuperNIC per bay is the drawing's "
    "choice, and the published design does not support it: the example "
    "fanless tray in NVIDIA's MGX 1.2 specification, contributed to the "
    "Open Compute Project in October 2026, has three wide front bays, so "
    "a real bay module probably carries several cards. NVIDIA has not "
    "published how the eight SuperNICs are divided among the bays."
)

_SUPERCHIP_DESC = (
    L(
        standard=(
            "One of the tray's two Vera Rubin superchip modules. NVIDIA puts 72 "
            "Rubin GPUs and 36 Vera CPUs in the rack's 18 compute trays, which is "
            "four GPUs and two CPUs per tray, so each module carries two Rubin "
            "GPUs and one Vera CPU (88 cores of NVIDIA's own Arm design). NVIDIA "
            "counts about 17,000 components per superchip. The module's front "
            "edge mates to the midplane, which carries its power and links it to "
            "the front bays. One side touches the tray's coolant rail, where a "
            "blind-mate fluid coupling feeds its cold plates. Its rear edge mates "
            "to the rack's NVLink spine when the tray is pushed home. NVLink is "
            "NVIDIA's GPU-to-GPU interconnect; what it does once connected is the "
            "subject of DellPowerEdgeXE9712/."
        ),
        novice=(
            "This is one of the two Vera Rubin superchip modules in the "
            "tray. NVIDIA puts 72 Rubin graphics processors (GPUs) and 36 "
            "Vera processors (CPUs) in the rack's 18 compute trays. That "
            "works out to four GPUs and two CPUs in each tray, so each "
            "module holds two Rubin GPUs and one Vera CPU. A Vera CPU has "
            "88 cores that NVIDIA designed itself, in the Arm family. "
            "NVIDIA counts about 17,000 components on each superchip. The "
            "module makes three connections. Its front edge plugs into the "
            "midplane, the circuit board in the middle of the tray, which "
            "brings its power and links it to the front bays. One of its "
            "sides touches the tray's coolant rail, where a self-aligning "
            "liquid connector feeds the cold plates that carry heat off its "
            "chips. Its rear edge connects to the rack's NVLink spine when "
            "the tray is pushed all the way in. NVLink is NVIDIA's "
            "connection between GPUs. What it does once it is connected is "
            "the subject of the DellPowerEdgeXE9712 twin."
        ),
        expert=(
            "One of two Vera Rubin superchip modules. 72 Rubin GPUs and 36 "
            "Vera CPUs across 18 trays means two GPUs and one 88-core Vera "
            "per module; about 17,000 components per superchip (NVIDIA). "
            "Front edge mates to the midplane for power and the front bays, "
            "one side to the coolant rail through a blind-mate fluid "
            "coupling, rear edge to the NVLink spine. See "
            "DellPowerEdgeXE9712/ for the domain."
        ),
    )
)

REGIONS: list[TrayRegion] = [
    TrayRegion(
        id="fabric",
        kind="fabric",
        label="Scale-out network cables",
        x=2.0, y=8.0, w=8.0, h=36.0,
        in_tray=False,
        description=(
            L(
                standard=(
                    "The cables of the scale-out network, which join this rack to "
                    "others. They plug into the faceplates of the eight SuperNICs "
                    "and the DPU, nine in this drawing, and they stay in the rack "
                    "when a tray comes out. They are outside the tray, so they do "
                    "not count against the tray's zero, and the twin shows the "
                    "count so that the zero is not read as a claim about the whole "
                    "rack. A module swap in the front bays means unplugging that "
                    "module's cable and plugging it back."
                ),
                novice=(
                    "These are the cables of the network that joins this rack to "
                    "other racks, which engineers call the scale-out network. They "
                    "plug into the front faces of the eight SuperNIC network cards "
                    "and the DPU, so there are nine in this drawing. When a tray is "
                    "pulled out, they stay behind in the rack. They are outside "
                    "the tray, so they do not count against the tray's total of "
                    "zero cables. The twin shows how many there are so that nobody "
                    "reads that zero as a claim about the whole rack. Swapping a "
                    "module in one of the front bays means unplugging that module's "
                    "cable and plugging it back in afterwards."
                ),
                expert=(
                    "Scale-out network cables to other racks, on the faceplates of "
                    "the eight SuperNICs and the DPU: nine here. They stay with the "
                    "rack when a tray comes out and sit outside the tray's zero; "
                    "the count is shown so the zero is not read as a rack claim. A "
                    "front-bay swap means unplugging and replugging that module's "
                    "cable."
                ),
            )
        ),
    ),
    *[
        TrayRegion(
            id=f"nic-{i + 1}",
            kind="network",
            label=f"ConnectX-9 {i + 1}",
            x=_FRONT_X, y=_NIC_Y0 + i * _ROW_H, w=_FRONT_W, h=_ROW_H,
            description=_NIC_DESC,
        )
        for i in range(NICS)
    ],
    TrayRegion(
        id="dpu",
        kind="dpu",
        label="BlueField-4 DPU",
        x=_FRONT_X, y=_NIC_Y0 + 8 * _ROW_H, w=_FRONT_W, h=_ROW_H,
        description=(
            L(
                standard=(
                    "The NVIDIA BlueField-4 data processing unit (DPU), one per "
                    "tray by NVIDIA's count. A DPU is a network card with its own "
                    "processor: it runs networking, storage and security services "
                    "apart from the host, so they do not take cycles from the "
                    "superchips. Like the SuperNICs it sits in a front bay and "
                    "reaches the tray through the midplane."
                ),
                novice=(
                    "This is the NVIDIA BlueField-4 data processing unit, or DPU. "
                    "By NVIDIA's count there is one in each tray. A DPU is a "
                    "network card that has a processor of its own. It runs the "
                    "services for networking, storage and security separately from "
                    "the main computer, so that those services do not take working "
                    "time away from the superchips. Like the SuperNIC network "
                    "cards, it sits in a bay at the front and connects to the rest "
                    "of the tray through the midplane, the circuit board in the "
                    "middle."
                ),
                expert=(
                    "The BlueField-4 DPU, one per tray by NVIDIA's count: "
                    "networking, storage and security services run apart from the "
                    "host. In a front bay, reaching the tray through the midplane "
                    "like the SuperNICs."
                ),
            )
        ),
    ),
    TrayRegion(
        id="ssd",
        kind="storage",
        label="NVMe module",
        x=_FRONT_X, y=_NIC_Y0 + 9 * _ROW_H, w=_FRONT_W, h=_ROW_H,
        description=(
            L(
                standard=(
                    "Local NVMe solid-state storage for boot and scratch data. "
                    "NVIDIA's description of the front bays, in the sources read "
                    "for this twin, names the SuperNICs and the DPU. A local "
                    "storage module and its place in a front bay are the "
                    "drawing's stand-in, labelled illustrative. It mates to the "
                    "midplane for power and data like every other module."
                ),
                novice=(
                    "This is the tray's own solid-state storage, of the fast NVMe "
                    "type. The tray starts up from it and uses it for temporary "
                    "working files. In the sources read for this twin, NVIDIA's "
                    "description of the front bays names the SuperNIC network cards "
                    "and the DPU, and does not mention storage. So a storage "
                    "module in a front bay is something this drawing has put in as "
                    "a stand-in, and it is labelled illustrative. Like every other "
                    "module, it connects to the midplane for power and data."
                ),
                expert=(
                    "Local NVMe for boot and scratch. NVIDIA's front-bay "
                    "description, in the sources read, names only the SuperNICs and "
                    "the DPU; this module and its bay are the drawing's stand-in, "
                    "labelled illustrative. It mates to the midplane for power and "
                    "data."
                ),
            )
        ),
    ),
    TrayRegion(
        id="bmc",
        kind="management",
        label="Management module",
        x=_FRONT_X, y=_NIC_Y0 + 10 * _ROW_H, w=_FRONT_W, h=_ROW_H,
        description=(
            L(
                standard=(
                    "The tray's management controller: the small computer that "
                    "reads sensors, sequences power and reports module health "
                    "whether or not the superchips are running. That a tray has "
                    "one is safe to say. That it is a separate front-bay module "
                    "is the drawing's assumption. It matters to this twin because "
                    "the midplane carries a management signal to every module, "
                    "which is how a failing module is named without opening the "
                    "tray. DellIDRAC/ is the same job on a Dell server."
                ),
                novice=(
                    "This is the tray's management controller. It is a small "
                    "computer that reads the sensors, switches the parts on in the "
                    "right order, and reports on the health of each module. It does "
                    "this whether or not the superchips are running. It is safe to "
                    "say that a tray has one. That it is a separate module in a "
                    "front bay is an assumption made by this drawing. It matters to "
                    "this twin because the midplane carries a management signal to "
                    "every module. That signal is how a failing module can be "
                    "named without opening the tray. The DellIDRAC twin shows the "
                    "same job being done on a Dell server."
                ),
                expert=(
                    "The tray's management controller: sensors, power sequencing "
                    "and module health, independent of the superchips. That a tray "
                    "has one is safe; a separate front-bay module is the drawing's "
                    "assumption. The midplane's management signal to every module "
                    "is how a failing one is named without opening the tray. "
                    "DellIDRAC/ is the same job on a Dell server."
                ),
            )
        ),
    ),
    TrayRegion(
        id="midplane",
        photo=PHOTO_GB200_TRAY_CABLES,
        kind="midplane",
        label="PCB midplane",
        x=_MID_X, y=_NIC_Y0, w=_MID_W, h=11 * _ROW_H,
        description=(
            L(
                standard=(
                    "A printed circuit board standing across the middle of the "
                    "tray, with connectors on both faces. NVIDIA describes the "
                    "Vera Rubin compute tray as redesigned around a PCB midplane, "
                    "which is what makes it, in NVIDIA's words, 'cable-free, "
                    "hose-free, and fanless'. Every module slides in until its "
                    "connector meets the midplane's. That is a blind mate: the "
                    "two halves find each other on guide pins, without anyone "
                    "seeing or touching the joint. The power, data and management "
                    "wiring that a cable harness would carry is copper inside "
                    "this board. The cost is that the board is now the one part "
                    "every module depends on, and a joint nobody can see has to "
                    "be proven by test."
                ),
                novice=(
                    "This is the midplane. It is a printed circuit board that "
                    "stands across the middle of the tray, with connectors on both "
                    "of its faces. NVIDIA describes the Vera Rubin compute tray as "
                    "redesigned around this board. The board is what makes the "
                    "tray, in NVIDIA's words, 'cable-free, hose-free, and fanless'. "
                    "Each module slides in until its connector meets a connector "
                    "on the midplane. That kind of connection is called a blind "
                    "mate. The two halves find each other on guide pins, and nobody "
                    "has to see or touch the joint. In a tray built the older way, "
                    "a bundle of cables would carry the power, the data and the "
                    "management signals. Here those paths are copper tracks inside "
                    "this board. The price is that the board is now the one part "
                    "that every module depends on. And a joint that nobody can see "
                    "has to be proven by testing."
                ),
                expert=(
                    "The PCB midplane, connectors on both faces. NVIDIA describes "
                    "the tray as redesigned around it, hence 'cable-free, "
                    "hose-free, and fanless'. Every module blind-mates to it on "
                    "guide pins, and the harness's power, data and management "
                    "wiring is copper in the board. The cost: one part every module "
                    "depends on, and unseen joints proven only by test."
                ),
            )
        ),
    ),
    TrayRegion(
        id="superchip-a",
        kind="compute",
        label="Vera Rubin superchip A",
        x=_REAR_X, y=8.0, w=_REAR_W, h=16.0,
        description=_SUPERCHIP_DESC,
    ),
    TrayRegion(
        id="liquid-rail",
        kind="liquid",
        label="Coolant rail",
        x=_REAR_X, y=24.0, w=_REAR_W, h=4.0,
        description=(
            "The tray's internal coolant path, drawn as one rail between "
            "the two superchip modules. 'Hose-free' is NVIDIA's word for "
            "the inside of the tray, and NVIDIA describes 'new internal "
            "tray manifolds'. Blind-mate fluid couplings take the place "
            "of flexible hoses. The drawing differs from the published "
            "design in two ways, and the published design is the one to "
            "trust. First, NVIDIA's MGX 1.2 specification, contributed "
            "to the Open Compute Project in October 2026, puts the "
            "manifold beside the midplane, in the zone where fans used "
            "to be, as one 'manifold and midplane assembly'. It is not a "
            "rail between the superchips. Second, the specification's "
            "front bays take liquid too, through blind-mate quick "
            "disconnects, and it says all of the tray's cooling is done "
            "by the liquid loop. The twin counts a coolant coupling only "
            "for the two superchip modules, so its count of fluid joins "
            "is too low for a tray built to that specification. The "
            "specification gives an example tray and does not name Vera "
            "Rubin. Why a fanless machine works at all is "
            "DellPowerEdgeXE8812/."
        ),
    ),
    TrayRegion(
        id="superchip-b",
        kind="compute",
        label="Vera Rubin superchip B",
        x=_REAR_X, y=28.0, w=_REAR_W, h=16.0,
        description=_SUPERCHIP_DESC,
    ),
    TrayRegion(
        id="power-board",
        kind="power",
        label="Power entry board",
        x=_REAR_X, y=46.0, w=_REAR_W, h=6.0,
        description=(
            "Where the rack's direct current enters the tray. Its rear "
            "edge clips onto the rack's busbar when the tray is pushed "
            "home, and its front edge mates to the midplane, which "
            "distributes power to every module. NVIDIA has not published "
            "the tray's power stage as a separate board; the block is the "
            "drawing's way of giving the power path one mate to count. "
            "One press report, read only through a search summary, quotes "
            "an NVIDIA engineer saying a power cable remains at the tray; "
            "the twin follows NVIDIA's MGX 1.2 specification, which "
            "describes blind-mate power from a busbar, and shows the join "
            "as an edge mate, outside the count of internal cables either "
            "way."
        ),
    ),
    TrayRegion(
        id="rack-spine",
        photo=PHOTO_GB200_NVL72_RACK,
        kind="rackspine",
        label="NVLink spine",
        x=86.0, y=6.0, w=5.0, h=39.0,
        in_tray=False,
        description=(
            L(
                standard=(
                    "The rack's NVLink spine, at the back of the rack. NVIDIA "
                    "builds it from four preassembled cable cartridges holding "
                    "5,000 copper cables (NVIDIA's figure), which join the 18 compute trays "
                    "to the 9 NVLink switch trays. So the rack is not cable-free, "
                    "and NVIDIA does not say it is: the claim is about the tray. "
                    "The cables that remain are in a cartridge built and tested "
                    "as one part, and the tray meets it through blind-mate "
                    "connectors when it is pushed in. The domain those cables "
                    "form is DellPowerEdgeXE9712/."
                ),
                novice=(
                    "This is the rack's NVLink spine, at the back of the rack. "
                    "NVLink is NVIDIA's connection between GPUs. NVIDIA builds the "
                    "spine from four cartridges, each a block of cables put "
                    "together in advance. By NVIDIA's figure they hold 5,000 copper "
                    "cables, which join the 18 compute trays to the 9 NVLink "
                    "switch trays. So the rack is not free of cables, and NVIDIA "
                    "does not say that it is. The claim is about the tray. The "
                    "cables that remain are inside a cartridge that is built and "
                    "tested as one part. The tray connects to it through "
                    "self-aligning connectors when it is pushed in. The group of "
                    "GPUs that those cables create is the subject of the "
                    "DellPowerEdgeXE9712 twin."
                ),
                expert=(
                    "The NVLink spine at the rear: four preassembled cartridges "
                    "holding 5,000 copper cables (NVIDIA's figure) joining 18 "
                    "compute trays to 9 switch trays. The rack is not cable-free "
                    "and NVIDIA does not claim it; the claim is the tray's. The "
                    "tray blind-mates to the cartridge. The resulting domain is "
                    "DellPowerEdgeXE9712/."
                ),
            )
        ),
    ),
    TrayRegion(
        id="rack-coolant",
        kind="rackcoolant",
        label="Rack manifold",
        x=93.0, y=20.0, w=5.0, h=12.0,
        in_tray=False,
        description=(
            "The rack's coolant manifold: a supply pipe and a return pipe "
            "running the height of the rack. NVIDIA designs these racks "
            "for coolant delivered at 45 degrees Celsius. The tray's "
            "coolant path joins the manifold at the rear. NVIDIA's MGX "
            "1.2 specification, contributed to the Open Compute Project "
            "in October 2026, describes the join: quick-disconnect "
            "fittings on the tray, each held in a spring-loaded float "
            "mechanism, push into sockets on the rack manifold as the "
            "tray slides home. That is a blind mate, with no hose "
            "connected by hand. StorageReview's report from the January "
            "2026 launch says 'two liquid inlet and outlet hoses' are "
            "the tray's only external connections. A coolant loop needs "
            "a supply and a return, and reading the report as a "
            "description of those two fittings is the twin's "
            "interpretation. The twin draws one edge "
            "coupling, standing for the supply and return pair, and does "
            "not count it as inside the tray. The loop beyond the "
            "manifold is DellIR7000/."
        ),
    ),
    TrayRegion(
        id="rack-busbar",
        kind="rackpower",
        label="Rack busbar",
        x=86.0, y=47.0, w=12.0, h=7.0,
        in_tray=False,
        description=(
            L(
                standard=(
                    "The rack's busbar: a metal bar running the height of the "
                    "rack that carries direct current from the power shelves to "
                    "every tray. NVIDIA's rack design includes a liquid-cooled "
                    "busbar rated up to 5,000 amps. A tray clips onto it as it "
                    "slides in, so no power cord is plugged in by hand."
                ),
                novice=(
                    "This is the rack's busbar. It is a metal bar that runs the "
                    "full height of the rack. It carries direct current from the "
                    "power shelves, the units that convert the building's "
                    "electricity, to every tray. NVIDIA's design for the rack "
                    "includes a busbar that is cooled by liquid and rated for up to "
                    "5,000 amps. A tray clips onto the bar as it slides into the "
                    "rack. So nobody has to plug in a power cord by hand."
                ),
                expert=(
                    "The busbar: full-height DC distribution from the power shelves "
                    "to every tray, liquid-cooled and rated to 5,000 A in NVIDIA's "
                    "design. Trays clip on as they slide in."
                ),
            )
        ),
    ),
]

BY_ID: dict[str, TrayRegion] = {r.id: r for r in REGIONS}


def scope_of(source: str, target: str) -> str:
    """Derive a connection's scope from its two ends.

    ``internal``: a module to the tray's midplane or coolant rail.
    ``edge``: something in the tray to something outside it. Anything else
    cannot be drawn: two modules joined directly would be a cable by another
    name, and two outside regions are not this twin's subject."""
    a, b = BY_ID[source], BY_ID[target]
    if a.in_tray and b.in_tray:
        if a.kind in BACKBONE_KINDS or b.kind not in BACKBONE_KINDS:
            raise ValueError(
                f"{source} -> {target}: inside the tray a module mates only "
                "to the midplane or the coolant rail"
            )
        return "internal"
    if a.in_tray and b.kind in OUTSIDE_KINDS:
        return "edge"
    raise ValueError(f"{source} -> {target}: not a join this drawing can hold")


def join_of(scope: str, carrier: str, target_kind: str, design: str = "midplane") -> str:
    """How a join is made under ``design``.

    The two designs differ only inside the tray. ``midplane``: every
    internal join is a blind mate. ``cabled``: every internal electrical
    join is cabling and every internal fluid join is hoses. At the edge,
    both designs meet the rack by blind mate and take scale-out network
    cables on the faceplate."""
    if scope == "edge":
        return "cable" if target_kind == "fabric" else "blindmate"
    if design == "midplane":
        return "blindmate"
    if design == "cabled":
        return "cable" if carrier == "electrical" else "hose"
    raise ValueError(f"unknown design {design!r}")


def cables_in(c: Connection, design: str) -> int:
    """Cables this join needs under ``design``. A blind mate carries all of
    its media through one connector; cabling needs one cable per medium."""
    if join_of(c.scope, c.carrier, BY_ID[c.target].kind, design) != "cable":
        return 0
    return len(c.media) if c.scope == "internal" else 1


def hoses_in(c: Connection, design: str) -> int:
    """Hoses this join needs under ``design``: a supply and a return."""
    if join_of(c.scope, c.carrier, BY_ID[c.target].kind, design) != "hose":
        return 0
    return 2


def _conn(cid: str, source: str, target: str, carrier: str, media: list[str]) -> Connection:
    scope = scope_of(source, target)
    return Connection(
        id=cid,
        source=source,
        target=target,
        carrier=carrier,
        media=media,
        scope=scope,
        join=join_of(scope, carrier, BY_ID[target].kind),
    )


_ELECTRICAL = ["power", "data", "management"]
NIC_IDS = [f"nic-{i + 1}" for i in range(NICS)]
SUPERCHIP_IDS = ["superchip-a", "superchip-b"]
FRONT_BAY_IDS = NIC_IDS + ["dpu", "ssd", "bmc"]
#: Every module that mates to the midplane, in the order the trace seats them.
MODULE_IDS = ["power-board"] + SUPERCHIP_IDS + FRONT_BAY_IDS

#: What each module's midplane connector carries.
MODULE_MEDIA: dict[str, list[str]] = {
    "power-board": ["power"],
    "superchip-a": _ELECTRICAL,
    "superchip-b": _ELECTRICAL,
    **{n: _ELECTRICAL for n in NIC_IDS},
    "dpu": _ELECTRICAL,
    "ssd": ["power", "data"],
    "bmc": ["power", "management"],
}

CONNECTIONS: list[Connection] = [
    # Internal, electrical: every module to the midplane, exactly once.
    *[_conn(f"mate-{m}", m, "midplane", "electrical", MODULE_MEDIA[m]) for m in MODULE_IDS],
    # Internal, fluid: each superchip module to the coolant rail.
    *[_conn(f"fluid-{m}", m, "liquid-rail", "fluid", ["coolant"]) for m in SUPERCHIP_IDS],
    # Edge: made together when the tray is pushed into the rack.
    _conn("edge-busbar", "power-board", "rack-busbar", "electrical", ["power"]),
    *[_conn(f"edge-nvlink-{m[-1]}", m, "rack-spine", "electrical", ["data"]) for m in SUPERCHIP_IDS],
    _conn("edge-coolant", "liquid-rail", "rack-coolant", "fluid", ["coolant"]),
    # Edge: scale-out network cables on the faceplate. Real cables.
    *[_conn(f"cable-{m}", m, "fabric", "electrical", ["data"]) for m in NIC_IDS + ["dpu"]],
]

INTERNAL = [c for c in CONNECTIONS if c.scope == "internal"]
EDGE = [c for c in CONNECTIONS if c.scope == "edge"]
RACK_MATES = [c for c in EDGE if c.join == "blindmate"]
FACEPLATE = [c for c in EDGE if c.join == "cable"]

#: Parts seated during assembly: the midplane and every module.
PARTS = 1 + len(MODULE_IDS)


def connections_of(module: str) -> list[Connection]:
    """Every ledger entry whose tray-side end is ``module``."""
    return [c for c in CONNECTIONS if c.source == module]


ANATOMY = TrayAnatomy(
    id="vera-rubin-nvl72-compute-tray",
    name="NVIDIA Vera Rubin NVL72 · compute tray",
    vendor="NVIDIA",
    form_factor="One of 18 compute trays in a single-wide, liquid-cooled MGX rack",
    generation="Vera Rubin (third-generation MGX rack)",
    year=2026,
    width=100.0,
    height=60.0,
    regions=REGIONS,
    connections=CONNECTIONS,
    stats=[
        Stat(label="Rack", value="72 Rubin GPUs, 36 Vera CPUs in 18 compute trays; 9 NVLink switch trays (NVIDIA)"),
        Stat(label="Per tray", value="2 Vera Rubin superchips, 8 ConnectX-9 SuperNICs, 1 BlueField-4 DPU (NVIDIA)"),
        Stat(label="Tray design", value="'cable-free, hose-free, and fanless', built on a PCB midplane (NVIDIA)"),
        Stat(label="Assembly time", value="nearly two hours down to five minutes; 'up to 20x faster' (NVIDIA's claims, March 2026)"),
        Stat(label="NVIDIA's other figures", value="'more than 1.5 hours' to about 5 minutes and 'up to 18x' (January 2026); 'two hours' to five minutes (Jensen Huang, January 2026); 'from hours to one minute' (July 2026)"),
        Stat(label="Reported figure", value="about 100 minutes for a GB300 tray (StorageReview's report of the CES 2026 launch); the twin's cabled total is fitted to it"),
        Stat(label="Cables inside the tray", value="0 in this drawing's ledger; 43 in the Blackwell tray per Jensen Huang"),
        Stat(label="Cables in the rack", value="5,000 copper cables in four spine cartridges (NVIDIA)"),
        Stat(label="Coolant", value="designed for 45 °C supply (NVIDIA)"),
        Stat(label="Service", value="'the compute tray must be taken offline during maintenance' (NVIDIA)"),
        Stat(label="Status", value="shipping: NVIDIA reported on November 17, 2026 that Vera Rubin NVL72 'has shipped', with racks running at named cloud partners"),
        Stat(label="Name", value="shown in March 2025 as Vera Rubin NVL144; shipping as Vera Rubin NVL72. NVIDIA now uses 'NVL144' for a later Kyber rack"),
        Stat(label="This drawing", value="15 parts, 16 internal mates, 4 rack mates, 9 faceplate cables (illustrative); the published MGX 1.2 example tray has three front bays, not eleven"),
    ],
    overview=L(
        novice=(
            "This is one shelf of a very large computer. NVIDIA's Vera "
            "Rubin NVL72 is a cabinet, called a rack, that holds 72 "
            "graphics processors (GPUs, the chips that do the arithmetic "
            "of artificial intelligence). They sit on 18 shelves called "
            "compute trays, and this picture looks down into one tray "
            "with its lid off. In most computers the parts are joined by "
            "bundles of cable that a person plugs in one at a time. Here "
            "there are none. A circuit board called the midplane stands "
            "across the middle of the tray, and every part slides in "
            "until its plug meets a socket on that board. NVIDIA says "
            "building one of these trays takes five minutes, where the "
            "tray before it took nearly two hours. (NVIDIA has given other "
            "numbers too, from an hour and a half to 'hours' for the "
            "old tray and as little as one minute for the new one.) "
            "The picture is a teaching sketch. NVIDIA's published "
            "design shows three wide bays at the front, where this "
            "sketch draws eleven narrow ones, and it carries cooling "
            "liquid to the front parts as well. The picture also shows "
            "what is outside the tray: the rack's power bar, its cooling "
            "pipes and its bundle of link cables at the back, and network "
            "cables at the front. Cables still exist there. The claim "
            "this model examines is the narrow one: no cables inside the "
            "tray. The name can confuse: NVIDIA first called this rack "
            "NVL144, counting two chips inside each GPU, and now calls it "
            "NVL72."
        ),
        plain=(
            "One compute tray of the NVIDIA Vera Rubin NVL72 rack, seen "
            "from above. The rack holds 72 Rubin GPUs and 36 Vera CPUs in "
            "18 of these trays. NVIDIA redesigned the tray around a "
            "midplane, a circuit board across the middle with connectors "
            "on both sides. Every module slides in and plugs straight "
            "into it, so there are no cables inside the tray. NVIDIA says "
            "this cut assembly from nearly two hours to five minutes. The "
            "front bays hold eight network cards and a data processing "
            "unit, the rear holds two superchip modules, each with two "
            "GPUs and one CPU, and the power board. The layout is a "
            "sketch: NVIDIA's published MGX 1.2 design shows three wide "
            "front bays, not eleven slots, and feeds coolant to the "
            "front bays as well as the superchips. Outside the tray, the "
            "drawing shows the rack's busbar, coolant manifold and NVLink "
            "spine at the rear and the network cables at the front. "
            "Cables remain there; the zero is about the tray. NVIDIA "
            "first announced the rack as NVL144 and ships it as NVL72."
        ),
        standard=(
            "One compute tray of the NVIDIA Vera Rubin NVL72, drawn from "
            "above with the front at the left. The rack carries 72 Rubin "
            "GPUs and 36 Vera CPUs in 18 compute trays beside 9 NVLink "
            "switch trays. NVIDIA rebuilt the tray around a PCB midplane, "
            "a circuit board standing across the tray with connectors on "
            "both faces, and describes the result as 'cable-free, "
            "hose-free, and fanless'. Every module blind-mates to the "
            "midplane: it slides in on guides until its connector meets "
            "the board's, with no cable in between. The front bays hold "
            "eight ConnectX-9 SuperNICs and one BlueField-4 DPU (NVIDIA's "
            "counts) plus a storage and a management module (the "
            "drawing's). Behind the midplane sit two Vera Rubin superchip "
            "modules, each two GPUs and one CPU, either side of a coolant "
            "rail, and the power entry board. NVIDIA's claim is assembly "
            "in five minutes against nearly two hours for the Blackwell "
            "tray; its other statements run from 'more than 1.5 hours' "
            "to 'hours' for the old tray and down to 'one minute' for "
            "the new one. The drawing is a logical sketch and departs "
            "from the design NVIDIA contributed to the Open Compute "
            "Project in October 2026 (MGX 1.2). That specification's "
            "example fanless tray has three wide front bays where this "
            "drawing has eleven slots, puts the coolant manifold with "
            "the midplane and not between the superchips, and feeds "
            "liquid to the front bays as well. The drawing keeps the "
            "rest of the picture in view: the "
            "rack's busbar, coolant manifold and NVLink spine sit outside "
            "the tray at the rear, the spine alone holding 5,000 "
            "copper cables, and nine network cables plug into the "
            "faceplate. The twin counts every join and reports the tray's "
            "internal cables as a number derived from that ledger. The "
            "rack was announced in March 2025 as Vera Rubin NVL144, "
            "counting GPU dies; the shipping name, Vera Rubin NVL72, "
            "counts GPU packages."
        ),
        technical=(
            "Vera Rubin NVL72 compute tray, top-down, front at x = 0. "
            "Rack: 72 Rubin GPUs, 36 Vera CPUs, 18 compute trays, 9 "
            "NVLink switch trays. Tray: PCB midplane; front bays with 8 "
            "ConnectX-9 and 1 BlueField-4 (NVIDIA) plus storage and "
            "management modules (illustrative); rear with 2 superchip "
            "modules (2 GPUs + 1 CPU each), a coolant rail and the power "
            "entry board. Ledger: 14 electrical blind mates to the "
            "midplane, 2 fluid blind mates to the rail, 4 rack-side edge "
            "mates, 9 faceplate cables. Internal cables are counted from "
            "the ledger's joins. NVIDIA's claims: 'cable-free, hose-free, "
            "and fanless'; nearly two hours to five minutes. Departures "
            "from the published MGX 1.2 example tray: it has 3 front "
            "bays (not 11 slots), a manifold-and-midplane assembly (not "
            "a rail between the superchips) and liquid to the front "
            "bays. The spine holds 5,000 copper cables. Formerly "
            "announced as NVL144."
        ),
        expert=(
            "VR NVL72 compute tray: PCB midplane, 14 electrical + 2 fluid "
            "blind mates, 0 internal cables (ledgered). Edge: busbar, 2 "
            "NVLink, coolant; 9 faceplate cables. Spine about 5,000 "
            "cables. Ex-NVL144."
        ),
    ),
    sources=[
        SourceLink(
            label="NVIDIA developer blog — Vera Rubin POD: seven chips, five rack-scale systems, one AI supercomputer (March 16, 2026): PCB midplane, 'cable-free, hose-free, and fanless', nearly two hours to five minutes, 'up to 20x', tray contents, 18 + 9 trays, four spine cartridges with 5,000 copper cables, 45 °C coolant, 'Kyber NVL144'",
            url="https://developer.nvidia.com/blog/nvidia-vera-rubin-pod-seven-chips-five-rack-scale-systems-one-ai-supercomputer",
        ),
        SourceLink(
            label="NVIDIA developer blog — Inside the NVIDIA Vera Rubin Platform (January 5, 2026): 'more than 1.5 hours' to about 5 minutes, 'up to 18x', 'the compute tray must be taken offline during maintenance', internal liquid manifold and quick-disconnects",
            url="https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/",
        ),
        SourceLink(
            label="NVIDIA press release — NVIDIA Kicks Off the Next Generation of AI With Rubin (January 5, 2026): 'modular, cable-free tray design enables up to 18x faster assembly and servicing than Blackwell'",
            url="https://nvidianews.nvidia.com/news/rubin-platform-ai-supercomputer",
        ),
        SourceLink(
            label="Open Compute Project — MGX Accelerated Computing Rack and Trays Design Specification, revision 1.2.0 (NVIDIA, effective October 6, 2026): fanless tray with a manifold and midplane assembly, three front bays in the example, blind-mate quick disconnects to modules and to the rack manifold, 5,000 A busbar, 250 kW. It does not name Vera Rubin",
            url="https://www.opencompute.org/wp-content/uploads/2026/10/MGX-Accelerated-Computing-Rack-and-Trays-Specification-1.2.0-Final.pdf",
        ),
        SourceLink(
            label="StorageReview — NVIDIA launches Vera Rubin architecture at CES 2026 (January 6, 2026): 'uses only PCBs and connectors', blind-mate into the rack, approximately 100 minutes for a GB300 tray, 18x, 'two liquid inlet and outlet hoses', 88-core Vera",
            url="https://www.storagereview.com/news/nvidia-launches-vera-rubin-architecture-at-ces-2026-the-vr-nvl72-rack",
        ),
        SourceLink(
            label="SDxCentral — NVIDIA opens up Vera Rubin rack and tray designs to OCP (October 12, 2026): MGX 1.2, cable- and fan-free trays, cold plates swapped 'without any unwanted spillage', 5,000 A busbar, up to 250 kW",
            url="https://www.sdxcentral.com/news/nvidia-opens-up-vera-rubin-rack-and-tray-designs-to-ocp/",
        ),
        SourceLink(
            label="NVIDIA press release — Vera Rubin ramps into full production (May 31, 2026): production shipments 'set to begin starting this fall'",
            url="https://nvidianews.nvidia.com/news/vera-rubin-full-production-agentic-ai-factory",
        ),
        SourceLink(
            label="NVIDIA press release — financial results for the third quarter of fiscal 2027 (November 17, 2026): Vera Rubin NVL72 'has shipped', racks running at named partners",
            url="https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027",
        ),
        SourceLink(
            label="NVIDIA blog — Vera Rubin driving performance per watt (July 21, 2026): 'no cables, fans or hoses in the tray', assembly 'from hours to one minute'",
            url="https://blogs.nvidia.com/blog/vera-rubin/",
        ),
        SourceLink(
            label="NVIDIA blog — gigawatt AI factories at the OCP Global Summit (October 13, 2025): central PCB midplane, 'modular expansion bays', editor's note on the change of name from NVL144 to NVL72",
            url="https://blogs.nvidia.com/blog/gigawatt-ai-factories-ocp-vera-rubin",
        ),
        SourceLink(
            label="The Next Web — NVIDIA says Vera Rubin is in full production (July 21, 2026): systems shipping to named customers, volume shipments still ahead",
            url="https://thenextweb.com/news/nvidia-vera-rubin-full-production-customers",
        ),
        SourceLink(
            label="Tom's Hardware — NVIDIA expects to sell $20 billion of Vera Rubin systems in Q3 (August 27, 2026): first revenue shipments of NVL72 racks in August 2026",
            url="https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidia-expects-to-sell-usd20-billion-worth-of-vera-rubin-hardware-this-quarter-would-account-for-20-percent-of-data-center-revenue-its-fastest-ramp-in-company-history",
        ),
        SourceLink(
            label="Tom's Hardware — Jensen Huang CES 2026 Q&A: 'it used to take two hours to assemble this node', 'no cables, instead of 43 cables', '100% liquid-cooled instead of 80% liquid-cooled'",
            url="https://www.tomshardware.com/pc-components/gpus/jensen-huang-ces-2026-q-and-a",
        ),
        SourceLink(
            label="Fast Company — Where Nvidia is going, it doesn't need cables: 'We call it cableless—it actually has two cables', one for power and one for networking (read only through a search summary; the page returned 403)",
            url="https://www.fastcompany.com/91578917/nvidia-vera-rubin",
        ),
        SourceLink(
            label="The Register — Nvidia unpacks Vera Rubin rack system at CES (January 5, 2026): NVIDIA 'decided not to use the NVL144 naming convention' and counts packages, not dies",
            url="https://www.theregister.com/2026/01/05/ces_rubin_nvidia/",
        ),
    ],
)


# The landing page's prose. It lives here, beside the anatomy overview, so
# the first paragraph a reader meets is leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
ASSEMBLE_INTRO_TITLE = L(
    novice="Building one shelf of an AI computer, with no cables inside",
    plain="Assembling a compute tray that has no cables in it",
    standard="How a compute tray is built, and repaired, without a cable inside",
    technical="Vera Rubin NVL72 compute tray: blind-mate assembly and module service",
    expert="VR NVL72 tray assembly and service trace",
)

ASSEMBLE_INTRO = L(
    novice=(
        "Follow one tray from a table of loose parts to a working shelf "
        "in the rack, and then through a repair. First a circuit board "
        "called the midplane goes in. Then each part slides in until it "
        "plugs into that board: the power board, two big processor "
        "modules, and eleven smaller ones at the front. Nobody plugs in a "
        "cable. Next comes the slowest step, testing every joint, because "
        "these joints are hidden and cannot be checked by eye. Then the "
        "tray slides into the rack, the network cables are plugged into "
        "its front, and it goes to work. Later one network card fails and "
        "is swapped. Watch two counters. Cables inside the tray stays at "
        "zero. Beside it is what the same parts would need if they were "
        "wired the older way, and that number climbs to 38."
    ),
    plain=(
        "The trace builds one Vera Rubin NVL72 compute tray, puts it in "
        "the rack, and later replaces one failed network module. Each "
        "module slides in and blind-mates to the midplane: no cable is "
        "routed. The longest step is the test of every mate, since a "
        "blind joint cannot be inspected by eye. The counter to watch is "
        "cables inside the tray, which is counted from the list of joins "
        "and stays at zero. A second counter shows what the same modules "
        "would need if each power, data and management link were a "
        "separate cable. NVIDIA's claim is five minutes of assembly "
        "against nearly two hours for the tray it replaces."
    ),
    standard=(
        "The trace assembles one Vera Rubin NVL72 compute tray, inserts "
        "it in the rack, runs it, and then services it: one ConnectX-9 "
        "module fails and is replaced. It keeps a ledger of every join "
        "the drawing stands for. Fourteen modules blind-mate to the "
        "midplane and the two superchip modules also mate to the coolant "
        "rail, 16 internal mates in all, none of them a cable. Internal "
        "cables in the tray is counted from that ledger and reads zero on "
        "every step. Beside it runs a counterfactual: the same modules "
        "joined the older way, one cable for each power, data and "
        "management link and two hoses per coolant coupling, which comes "
        "to 38 cables and 4 hoses. That model is the twin's and is not a "
        "reconstruction of the Blackwell tray, for which NVIDIA's own "
        "figure is 43 cables. The times are fitted to two figures: "
        "NVIDIA's five minutes for this tray, and the roughly 100 "
        "minutes for the GB300 tray that StorageReview reported from "
        "NVIDIA's January 2026 launch. NVIDIA's own statements about "
        "the older tray range from 'more than 1.5 hours' to 'nearly two "
        "hours'. The longest stage is the test of "
        "every mate. NVIDIA has not published the tray's test procedure, "
        "so that stage is the twin's reading of what a blind joint costs."
    ),
    technical=(
        "Kit, midplane, power board, 2 superchips, 11 front-bay modules "
        "(16 internal blind mates), test (max dwell), insert (4 edge "
        "mates), 9 faceplate cables, run, fault on nic-3, service, "
        "returned. internalCablesInTray == 0 on every step, counted from "
        "the ledger; counterfactual 38 cables + 4 hoses from the same "
        "ledger under the cabled design. Time model fitted to NVIDIA's "
        "5 min and to about 100 min (StorageReview's report of NVIDIA's "
        "launch); test duration illustrative."
    ),
    expert=(
        "Assemble 15 parts, 16 blind mates, test, insert, cable the "
        "faceplate, run, swap nic-3. Internal cables 0 (ledgered); "
        "counterfactual 38 + 4 hoses. Cost sits in test."
    ),
)


# --- Isometric view (future_enhancements/15) -------------------------------
# ``z`` is how far a part's underside sits above the tray floor and
# ``height`` how tall it is drawn, both in this map's own units. They exist
# so the optional isometric view can extrude and explode the tray.
# ILLUSTRATIVE, not measured: neither NVIDIA nor the OCP specification was
# read for these. They keep the order right (the midplane stands taller than
# the modules that mate to it; the coolant rail is drawn as its own level
# above the boards so exploding the view lifts it clear). The view says so
# wherever it is shown.
_DEPTH: dict[str, tuple[float, float]] = {
    "fabric": (0, 2), "midplane": (0, 5), "superchip-a": (0, 2.5),
    "superchip-b": (0, 2.5), "power-board": (0, 2), "liquid-rail": (4, 1.2),
    "rack-spine": (0, 5), "rack-coolant": (0, 5), "rack-busbar": (0, 5),
    "dpu": (0, 3), "ssd": (0, 3), "bmc": (0, 3),
}
_DEPTH_BY_KIND: dict[str, tuple[float, float]] = {"network": (0, 3)}


def _with_depth(region):
    z, height = _DEPTH.get(region.id) or _DEPTH_BY_KIND[region.kind]
    return region.model_copy(update={"z": z, "height": height})


ANATOMY = ANATOMY.model_copy(update={"regions": [_with_depth(r) for r in ANATOMY.regions]})
