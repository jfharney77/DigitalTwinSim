"""The Vera Rubin NVL72 compute tray as data: regions, and the ledger of
every join the drawing stands for.

A stylized 100 x 60 top-down map of one compute tray, front at x = 0. It is
a logical drawing, not a board photo. Since 5 December 2026 (DCI-020) the
part list follows the one published drawing of this kind of tray: the
example fanless compute tray in NVIDIA's MGX Accelerated Computing Rack and
Trays specification, revision 1.2.0, contributed to the Open Compute Project
(section 5.5 and Figure 20). That figure shows two host processor modules
(HPMs) at the rear, one "manifold and midplane assembly" in the zone where
fans used to be, and three front bays, Bay B, Bay C, Bay B. The
specification does not name Vera Rubin and says that "specific module and
IO board designs are not included", so what sits in each bay is NVIDIA's
count from its own pages (eight ConnectX-9, one BlueField-4) divided among
the three bays by this twin. What the geometry is made to say:

* the manifold and midplane assembly is a strip between the front bays and
  the two HPMs, and every module touches it. There is no gap for a cable or
  a hose to cross;
* the only thing a module mates to inside the tray is that assembly, twice:
  once for IO and management signals and once for liquid. A
  module-to-module join cannot be constructed: ``scope_of`` raises;
* the rack's busbar, NVLink spine and coolant manifold are outside the
  tray's outline at the rear, and the scale-out network cabling is outside
  it at the front. Cables exist there, and the drawing shows them.

``CONNECTIONS`` is the ledger. Each entry's ``scope`` and ``join`` are
derived from its two ends. ``join_of`` takes a design, so the same ledger
can be counted as the fanless tray builds it (``"midplane"``) or as the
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
    CHASSIS_KINDS,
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
DPUS = 1
#: The front layout of the example fanless tray in the MGX 1.2 specification
#: (section 5.5, Figure 20): Bay B, Bay C, Bay B, with the bay widths the
#: figure prints, in millimetres.
FRONT_BAYS = 3
BAY_WIDTH_MM = {"bay-left": 130, "bay-center": 164, "bay-right": 130}
#: How NVIDIA's nine front-bay devices are divided among the three bays.
#: UNPUBLISHED: this split is the twin's. NVIDIA gives the totals only.
BAY_NICS = {"bay-left": 4, "bay-center": 0, "bay-right": 4}
BAY_DPUS = {"bay-left": 0, "bay-center": 1, "bay-right": 0}

# Time model, in whole seconds of hands-on work. ILLUSTRATIVE. The three
# constants were fitted in the first build to a fifteen-part module list
# that the MGX 1.2 specification contradicts (they made that list total
# NVIDIA's five minutes and StorageReview's roughly 100 minutes). They were
# not refitted when the part list was rebuilt on the specification: fitting
# a model to a claim and then showing the claim proves nothing. So the
# totals below are the model's own output and are not NVIDIA's figures.
# NVIDIA's are "~5 minutes" and "one minute" for this tray and "more than
# 1.5 hours", "two hours" and "nearly two hours" for the one before. See
# ``engine.assembly_seconds``.
SEAT_SECONDS = 20    # seat one part against its blind-mate connectors
CABLE_SECONDS = 140  # route, dress and connect one internal cable
HOSE_SECONDS = 95    # fit and clamp one internal hose

_BAY_Y0 = 8.0
_FRONT_X = 16.0
_FRONT_W = 24.0
_MID_X = 40.0
_MID_W = 6.0
_REAR_X = _MID_X + _MID_W
_REAR_W = 36.0

_BAY_SPLIT_NOTE = (
    "The bay itself is from NVIDIA's MGX 1.2 specification at the Open "
    "Compute Project, whose example fanless tray has three front bays: Bay "
    "B, Bay C, Bay B. What is in it is the twin's reading. NVIDIA says the "
    "tray's front bays hold eight ConnectX-9 SuperNICs and one BlueField-4 "
    "DPU and has not published how they are divided, and the "
    "specification says module designs are not part of it."
)


def _nic_bay_desc(side: str) -> str:
    return L(
        standard=(
            f"The {side} front bay, a Type B bay 130 mm wide in the published "
            "example tray. In this drawing its module carries four of the "
            "tray's eight NVIDIA ConnectX-9 SuperNICs. A SuperNIC is a "
            "network card built for accelerated computing: it carries the "
            "tray's traffic to other racks over the scale-out network "
            "(Ethernet or InfiniBand). The module slides in on its lever "
            "until its rear edge meets the manifold and midplane assembly, "
            "and two joins are made in that one motion. A blind-mate IO "
            "connector carries its data and management signals. A blind-mate "
            "quick disconnect (the specification names MQD-03) carries "
            "cooling liquid, because this tray has no fans and the front "
            "modules are liquid cooled too. Its front edge is the tray's "
            "faceplate, where four real network cables plug in, outside the "
            "tray. " + _BAY_SPLIT_NOTE
        ),
        novice=(
            f"This is the {side} bay at the front of the tray. In NVIDIA's "
            "published drawing of a tray like this one, the front has three "
            "bays, and this one is 130 millimetres wide. In this model the "
            "part that fills it holds four of the tray's eight ConnectX-9 "
            "SuperNICs. A SuperNIC is a network card made for this kind of "
            "computer. It carries the tray's traffic to other racks. The "
            "part slides in until its back edge meets the board assembly in "
            "the middle of the tray, and two connections are made at once. "
            "One is a plug that carries data and health signals. The other "
            "is a self-sealing coupling that carries cooling liquid, because "
            "this tray has no fans, so even the front parts are cooled by "
            "liquid. The front edge of the part is the face of the tray, and "
            "four real network cables plug in there, outside the tray. "
            "One caution. The bay comes from the published drawing. Putting "
            "four network cards in it is this model's choice: NVIDIA says "
            "the front bays hold eight SuperNICs and one DPU in total, and "
            "has not said which bay holds what."
        ),
        expert=(
            f"The {side} front bay: Type B, 130 mm, per the MGX 1.2 example "
            "fanless tray. Drawn holding four of the eight ConnectX-9 (the "
            "split is the twin's; NVIDIA publishes totals only). One motion "
            "makes two blind mates to the manifold and midplane assembly: "
            "the IO connector (data, management) and an MQD-03 liquid quick "
            "disconnect. Four faceplate cables, outside the tray."
        ),
    )


_SUPERCHIP_DESC = (
    L(
        standard=(
            "One of the tray's two Vera Rubin superchip modules. The MGX 1.2 "
            "specification calls a board like this a host processor module "
            "(HPM) and its example fanless tray has two, installed from the "
            "rear. NVIDIA puts 72 Rubin GPUs and 36 Vera CPUs in the rack's "
            "18 compute trays, which is four GPUs and two CPUs per tray, so "
            "each module carries two Rubin GPUs and one Vera CPU (88 cores of "
            "NVIDIA's own Arm design). NVIDIA counts about 17,000 components "
            "per superchip. The module's front edge meets the manifold and "
            "midplane assembly, where it makes two blind mates: IO and "
            "management signals to the front bays, and cooling liquid for "
            "its cold plates. Its rear edge mates to the rack's NVLink spine "
            "when the tray is pushed home. How direct current gets from the "
            "busbar clip to the module is not described in the specification "
            "text, and the ledger does not count it. NVLink is NVIDIA's "
            "GPU-to-GPU interconnect; what it does once connected is the "
            "subject of DellPowerEdgeXE9712/."
        ),
        novice=(
            "This is one of the two Vera Rubin superchip modules in the "
            "tray. NVIDIA's published drawing of a tray like this one has "
            "two large boards at the back, put in from the rear. NVIDIA puts "
            "72 Rubin graphics processors (GPUs) and 36 Vera processors "
            "(CPUs) in the rack's 18 compute trays. That works out to four "
            "GPUs and two CPUs in each tray, so each module holds two Rubin "
            "GPUs and one Vera CPU. A Vera CPU has 88 cores that NVIDIA "
            "designed itself, in the Arm family. NVIDIA counts about 17,000 "
            "components on each superchip. The module's front edge meets the "
            "board assembly in the middle of the tray and makes two "
            "connections there. One is a plug that carries data and health "
            "signals to and from the front bays. The other is a "
            "self-sealing coupling that feeds liquid to the cold plates that "
            "carry heat off its chips. Its rear edge connects to the rack's "
            "NVLink spine when the tray is pushed all the way in. NVLink is "
            "NVIDIA's connection between GPUs. One thing is missing from "
            "this picture on purpose: the published text does not say how "
            "electrical power travels from the back of the tray to this "
            "board, so the model does not count that path. What NVLink does "
            "once it is connected is the subject of the DellPowerEdgeXE9712 "
            "twin."
        ),
        expert=(
            "One of two Vera Rubin superchip modules (HPMs in MGX 1.2, "
            "rear-installed). Two GPUs and one 88-core Vera per module; "
            "about 17,000 components per superchip (NVIDIA). Front edge: IO "
            "blind mate and liquid blind mate to the manifold and midplane "
            "assembly. Rear edge: NVLink spine. Busbar-to-HPM power path "
            "unpublished and uncounted. See DellPowerEdgeXE9712/."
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
                    "others. They plug into the faceplates of the three front bay "
                    "modules: one for each of the eight SuperNICs and one for the "
                    "DPU, nine in this drawing, and they stay in the rack "
                    "when a tray comes out. They are outside the tray, so they do "
                    "not count against the tray's zero, and the twin shows the "
                    "count so that the zero is not read as a claim about the whole "
                    "rack. A bay module swap means unplugging every cable on "
                    "that module's face and plugging each one back: four for a "
                    "bay that holds four SuperNICs."
                ),
                novice=(
                    "These are the cables of the network that joins this rack to "
                    "other racks, which engineers call the scale-out network. They "
                    "plug into the front faces of the three modules at the front of "
                    "the tray. There is one cable for each of the eight SuperNIC "
                    "network cards and one for the DPU, so there are nine in this "
                    "drawing. When a tray is "
                    "pulled out, they stay behind in the rack. They are outside "
                    "the tray, so they do not count against the tray's total of "
                    "zero cables. The twin shows how many there are so that nobody "
                    "reads that zero as a claim about the whole rack. Swapping one "
                    "of the front modules means unplugging every cable on its face "
                    "and plugging each one back in afterwards. For a module that "
                    "holds four network cards, that is four cables."
                ),
                expert=(
                    "Scale-out network cables to other racks, on the faceplates of "
                    "the three bay modules, one per SuperNIC and one for the DPU: "
                    "nine here. They stay with the "
                    "rack when a tray comes out and sit outside the tray's zero; "
                    "the count is shown so the zero is not read as a rack claim. A "
                    "bay swap means unplugging and replugging every cable on that "
                    "module's face."
                ),
            )
        ),
    ),
    TrayRegion(
        id="bay-left",
        kind="network",
        label="Bay B · 4 ConnectX-9",
        x=_FRONT_X, y=_BAY_Y0, w=_FRONT_W, h=11.0,
        description=_nic_bay_desc("left"),
    ),
    TrayRegion(
        id="bay-center",
        kind="dpu",
        label="Bay C · BlueField-4 DPU",
        x=_FRONT_X, y=_BAY_Y0 + 11.0, w=_FRONT_W, h=14.0,
        description=(
            L(
                standard=(
                    "The centre front bay, a Type C bay 164 mm wide in the "
                    "published example tray. In this drawing its module "
                    "carries the NVIDIA BlueField-4 data processing unit "
                    "(DPU), one per tray by NVIDIA's count. A DPU is a "
                    "network card with its own processor: it runs "
                    "networking, storage and security services apart from "
                    "the host, so they do not take cycles from the "
                    "superchips. Like the other two bay modules it makes "
                    "two blind mates to the manifold and midplane assembly, "
                    "one for IO and management signals and one for liquid, "
                    "and takes one network cable on its face. "
                    + _BAY_SPLIT_NOTE + " The first build of this twin also "
                    "drew a storage module and a management module here. "
                    "Neither is in a source for this tray, and both were "
                    "removed."
                ),
                novice=(
                    "This is the middle bay at the front of the tray, the "
                    "widest of the three at 164 millimetres in NVIDIA's "
                    "published drawing. In this model the part that fills it "
                    "holds the BlueField-4 data processing unit, or DPU. By "
                    "NVIDIA's count there is one in each tray. A DPU is a "
                    "network card that has a processor of its own. It runs "
                    "the services for networking, storage and security "
                    "separately from the main computer, so that those "
                    "services do not take working time away from the "
                    "superchips. Like the two bays beside it, this part "
                    "makes two connections to the board assembly in the "
                    "middle of the tray, a plug for signals and a coupling "
                    "for cooling liquid, and one network cable plugs into "
                    "its front. The bay is from the published drawing. "
                    "Putting the DPU in this bay is this model's choice, "
                    "because NVIDIA has not said which bay holds what."
                ),
                expert=(
                    "The centre front bay: Type C, 164 mm, per the MGX 1.2 "
                    "example fanless tray. Drawn holding the BlueField-4 "
                    "DPU, one per tray by NVIDIA's count (the placement is "
                    "the twin's). Two blind mates to the manifold and "
                    "midplane assembly, IO and liquid; one faceplate cable. "
                    "The earlier storage and management modules had no "
                    "source and are gone."
                ),
            )
        ),
    ),
    TrayRegion(
        id="bay-right",
        kind="network",
        label="Bay B · 4 ConnectX-9",
        x=_FRONT_X, y=_BAY_Y0 + 25.0, w=_FRONT_W, h=11.0,
        description=_nic_bay_desc("right"),
    ),
    TrayRegion(
        id="midplane",
        photo=PHOTO_GB200_TRAY_CABLES,
        kind="midplane",
        label="Manifold and midplane assembly",
        x=_MID_X, y=4.0, w=_MID_W, h=45.0,
        description=(
            L(
                standard=(
                    "One assembly across the middle of the tray, in the zone "
                    "where an air-cooled tray keeps its fans. NVIDIA's MGX "
                    "1.2 specification calls the zone the Integrated Cooling "
                    "and IO Zone and the part a 'manifold and midplane "
                    "assembly'. It does two jobs. Its printed circuit board "
                    "carries blind-mate IO connectors that 'distribute IO "
                    "and management signals between modules and HPMs'. Its "
                    "manifold carries blind-mate quick disconnects that "
                    "'distribute liquid to the modules'. NVIDIA describes "
                    "the Vera Rubin compute tray as redesigned around a PCB "
                    "midplane, which is what makes it, in NVIDIA's words, "
                    "'cable-free, hose-free, and fanless'. Every module "
                    "slides in until its connectors meet this assembly's. "
                    "That is a blind mate: the two halves find each other on "
                    "guide features, without anyone seeing or touching the "
                    "joint. The cost is that this one part is now what every "
                    "module depends on, for signals and for cooling, and a "
                    "joint nobody can see has to be proven by test. The "
                    "specification also shows a second example tray with no "
                    "midplane at all, where the bays meet one large HPM "
                    "edge to edge. This twin draws the first example."
                ),
                novice=(
                    "This is the part in the middle of the tray that "
                    "everything else plugs into. In an older tray this strip "
                    "held a row of fans. Here there are no fans, and "
                    "NVIDIA's published drawing fills the space with one "
                    "part that does two jobs. It holds a circuit board, "
                    "called the midplane, with sockets for the data and "
                    "health signals that pass between the front parts and "
                    "the big processor boards. And it holds pipework, "
                    "called a manifold, with self-sealing couplings that "
                    "pass cooling liquid to each part. NVIDIA describes the "
                    "Vera Rubin compute tray as redesigned around a "
                    "midplane, and says that is what makes the tray "
                    "'cable-free, hose-free, and fanless'. Each part slides "
                    "in until its plugs meet this one. That kind of "
                    "connection is called a blind mate. The two halves find "
                    "each other on guides, and nobody has to see or touch "
                    "the joint. In a tray built the older way, bundles of "
                    "cable and rubber hose would do the same work. The "
                    "price is that this is now the one part every other "
                    "part depends on. And a joint that nobody can see has "
                    "to be proven by testing."
                ),
                expert=(
                    "The 'manifold and midplane assembly' of MGX 1.2 "
                    "section 5.5, in the Integrated Cooling and IO Zone: "
                    "blind-mate IO connectors for 'IO and management "
                    "signals between modules and HPMs' and blind-mate MQDs "
                    "for liquid. Every module mates to it twice. Single "
                    "point of dependence; unseen joints proven only by "
                    "test. The specification's second example uses "
                    "coplanar connections and no midplane; not drawn."
                ),
            )
        ),
    ),
    TrayRegion(
        id="manifold",
        kind="liquid",
        label="Manifold run to the rear couplings",
        x=_REAR_X, y=4.0, w=_REAR_W, h=3.0,
        description=(
            "The coolant pipe from the manifold and midplane assembly to "
            "the back of the tray, where it ends in the couplings that meet "
            "the rack. It is fixed in the chassis and is part of the tray "
            "before any module goes in, so nobody fits it as a hose. "
            "Figure 20 of NVIDIA's MGX 1.2 specification shows a pipe "
            "running along the side of the tray to a 'UQD08 in Float "
            "Mechanism' at each rear corner; the twin draws one run and one "
            "edge coupling, standing for the supply and return pair. "
            "'Hose-free' is NVIDIA's word for the inside of the tray, and "
            "NVIDIA describes 'new internal tray manifolds'. The "
            "specification's own wording is more careful: the fanless "
            "chassis allows 'tightly integrated liquid distribution to "
            "eliminate or minimize hoses'. Where this pipe runs is the "
            "drawing's simplification. Why a fanless machine works at all "
            "is DellPowerEdgeXE8812/."
        ),
    ),
    TrayRegion(
        id="superchip-a",
        kind="compute",
        label="Vera Rubin superchip A",
        x=_REAR_X, y=8.0, w=_REAR_W, h=18.0,
        description=_SUPERCHIP_DESC,
    ),
    TrayRegion(
        id="superchip-b",
        kind="compute",
        label="Vera Rubin superchip B",
        x=_REAR_X, y=26.0, w=_REAR_W, h=18.0,
        description=_SUPERCHIP_DESC,
    ),
    TrayRegion(
        id="busbar-clip",
        kind="power",
        label="Busbar clip",
        x=70.0, y=45.0, w=12.0, h=4.0,
        description=(
            "Where the rack's direct current enters the tray. The clip is "
            "fixed at the back of the chassis and grips the rack's busbar "
            "when the tray is pushed home; NVIDIA's MGX 1.2 specification "
            "refers to the 'IT busbar clip' and describes 'common blind "
            "mate power and liquid cooling interfaces'. It is not a module "
            "and nobody seats it. Two things here are not published and the "
            "twin does not fill them in. The specification text does not "
            "say how power passes from the clip to the two processor "
            "modules and the front bays, so the ledger counts no power "
            "join inside the tray, for the midplane design or for the "
            "cabled one. NVIDIA's statement that the tray has no cables "
            "covers that path; this twin's count does not. And the clip's "
            "position in the drawing is illustrative. The first build of "
            "this twin drew a separate power entry board here with a mate "
            "to the midplane. No source shows one, and it was removed. One "
            "press report, read only through a search summary, quotes an "
            "NVIDIA engineer saying a power cable remains at the tray; that "
            "would be at the edge, not inside."
        ),
    ),
    TrayRegion(
        id="rack-spine",
        photo=PHOTO_GB200_NVL72_RACK,
        kind="rackspine",
        label="NVLink spine",
        x=86.0, y=10.0, w=5.0, h=32.0,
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
        x=86.0, y=2.0, w=12.0, h=6.0,
        in_tray=False,
        description=(
            "The rack's coolant manifold: a supply pipe and a return pipe "
            "running the height of the rack. NVIDIA designs these racks "
            "for coolant delivered at 45 degrees Celsius. The tray's "
            "coolant path joins the manifold at the rear. NVIDIA's MGX "
            "1.2 specification, contributed to the Open Compute Project "
            "in October 2026, describes the join: quick-disconnect "
            "fittings on the tray (UQD-08), each held in a spring-loaded "
            "float mechanism, push into sockets (UQDB-08) on the rack "
            "manifold as the tray slides home. That is a blind mate, with "
            "no hose connected by hand. StorageReview's report from the "
            "January 2026 launch says 'two liquid inlet and outlet hoses' "
            "are the tray's only external connections. A coolant loop "
            "needs a supply and a return, and reading the report as a "
            "description of those two fittings is the twin's "
            "interpretation. The twin draws one edge coupling, standing "
            "for the supply and return pair, and does not count it as "
            "inside the tray. The loop beyond the manifold is DellIR7000/."
        ),
    ),
    TrayRegion(
        id="rack-busbar",
        kind="rackpower",
        label="Rack busbar",
        x=86.0, y=44.0, w=12.0, h=7.0,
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

    ``internal``: a module to the manifold and midplane assembly.
    ``edge``: something in the tray to something outside it. Anything else
    cannot be drawn: two modules joined directly would be a cable by another
    name, and two outside regions are not this twin's subject."""
    a, b = BY_ID[source], BY_ID[target]
    if a.in_tray and b.in_tray:
        if a.kind in BACKBONE_KINDS | CHASSIS_KINDS or b.kind not in BACKBONE_KINDS:
            raise ValueError(
                f"{source} -> {target}: inside the tray a module mates only "
                "to the manifold and midplane assembly"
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


#: What one blind-mate IO connector carries, in the specification's words:
#: the assembly distributes "IO and management signals between modules and
#: HPMs". Power is not in that sentence and is not counted (see the
#: ``busbar-clip`` region).
_IO_MEDIA = ["data", "management"]
SUPERCHIP_IDS = ["superchip-a", "superchip-b"]
FRONT_BAY_IDS = ["bay-left", "bay-center", "bay-right"]
NIC_BAY_IDS = [b for b in FRONT_BAY_IDS if BAY_NICS[b]]
#: Every module that mates to the assembly, in the order the trace seats
#: them: the two HPMs from the rear, then the three front bays.
MODULE_IDS = SUPERCHIP_IDS + FRONT_BAY_IDS


def _faceplate(bay: str) -> list[Connection]:
    """One scale-out cable per device in the bay (the twin's count)."""
    start = sum(BAY_NICS[b] for b in FRONT_BAY_IDS[: FRONT_BAY_IDS.index(bay)])
    nics = [
        _conn(f"cable-nic-{start + i + 1}", bay, "fabric", "electrical", ["data"])
        for i in range(BAY_NICS[bay])
    ]
    dpus = [
        _conn("cable-dpu", bay, "fabric", "electrical", ["data"])
        for _ in range(BAY_DPUS[bay])
    ]
    return nics + dpus


CONNECTIONS: list[Connection] = [
    # Internal, electrical: every module's IO connector to the assembly.
    *[_conn(f"mate-{m}", m, "midplane", "electrical", _IO_MEDIA) for m in MODULE_IDS],
    # Internal, fluid: every module's quick disconnect to the assembly. The
    # specification gives the front bays liquid as well as the HPMs.
    *[_conn(f"fluid-{m}", m, "midplane", "fluid", ["coolant"]) for m in MODULE_IDS],
    # Edge: made together when the tray is pushed into the rack.
    _conn("edge-busbar", "busbar-clip", "rack-busbar", "electrical", ["power"]),
    *[_conn(f"edge-nvlink-{m[-1]}", m, "rack-spine", "electrical", ["data"]) for m in SUPERCHIP_IDS],
    _conn("edge-coolant", "manifold", "rack-coolant", "fluid", ["coolant"]),
    # Edge: scale-out network cables on the faceplate. Real cables.
    *[c for bay in FRONT_BAY_IDS for c in _faceplate(bay)],
]

assert sum(BAY_NICS.values()) == NICS and sum(BAY_DPUS.values()) == DPUS

INTERNAL = [c for c in CONNECTIONS if c.scope == "internal"]
EDGE = [c for c in CONNECTIONS if c.scope == "edge"]
RACK_MATES = [c for c in EDGE if c.join == "blindmate"]
FACEPLATE = [c for c in EDGE if c.join == "cable"]

#: Parts seated during assembly: the manifold and midplane assembly and
#: every module. The chassis, with its busbar clip and its manifold run to
#: the rear couplings, is what they are seated in.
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
        Stat(label="Tray layout drawn", value="2 processor modules, 1 manifold and midplane assembly, 3 front bays (Bay B, Bay C, Bay B): the example fanless tray in NVIDIA's MGX 1.2 specification at OCP, Figure 20. The specification does not name Vera Rubin"),
        Stat(label="Assembly time", value="nearly two hours down to five minutes; 'up to 20x faster' (NVIDIA's claims, March 2026)"),
        Stat(label="NVIDIA's other figures", value="'more than 1.5 hours' to about 5 minutes and 'up to 18x' (January 2026); 'two hours' to five minutes (Jensen Huang, January 2026); 'from hours to one minute' (July 2026)"),
        Stat(label="Reported figure", value="about 100 minutes for a GB300 tray (StorageReview's report of the CES 2026 launch); the twin's times are no longer fitted to it"),
        Stat(label="The twin's times", value="illustrative: 20 s a seat, 140 s a cable, 95 s a hose give 120 s for this tray and 2,470 s for the same parts cabled. Neither is NVIDIA's figure"),
        Stat(label="Cables inside the tray", value="0 in this drawing's ledger; 43 in the Blackwell tray per Jensen Huang"),
        Stat(label="Cables in the rack", value="5,000 copper cables in four spine cartridges (NVIDIA)"),
        Stat(label="Coolant", value="designed for 45 °C supply (NVIDIA); 100% of tray cooling by the liquid loop, front bays included (MGX 1.2)"),
        Stat(label="Service", value="'the compute tray must be taken offline during maintenance' (NVIDIA)"),
        Stat(label="Status", value="shipping: NVIDIA reported on November 17, 2026 that Vera Rubin NVL72 'has shipped', with racks running at named cloud partners"),
        Stat(label="Name", value="shown in March 2025 as Vera Rubin NVL144; shipping as Vera Rubin NVL72. NVIDIA now uses 'NVL144' for a later Kyber rack"),
        Stat(label="This drawing", value="6 parts, 10 internal mates (5 IO, 5 liquid), 4 rack mates, 9 faceplate cables. The part list is the specification's; which bay holds which card, one cable per card and every position are illustrative"),
        Stat(label="Not counted", value="how power travels from the busbar clip to the modules inside the tray: the specification text does not say, so the ledger has no power join"),
    ],
    overview=L(
        novice=(
            "This is one shelf of a very large computer. NVIDIA's Vera "
            "Rubin NVL72 is a cabinet, called a rack, that holds 72 "
            "graphics processors (GPUs, the chips that do the arithmetic "
            "of artificial intelligence). They sit on 18 shelves called "
            "compute trays, and this picture looks down into one tray "
            "with its lid off. In most computers the parts are joined by "
            "bundles of cable that a person plugs in one at a time, and "
            "liquid cooling is joined by rubber hoses. Here there are "
            "none. One part stands across the middle of the tray, holding "
            "a circuit board called the midplane and the pipework for the "
            "cooling liquid. Every other part slides in until its plugs "
            "meet that one. The layout follows the one drawing NVIDIA has "
            "published of a tray like this, in a design document it gave "
            "to the Open Compute Project in October 2026: two big "
            "processor boards at the back, the midplane part in the "
            "middle, and three wide bays at the front. That document does "
            "not use the name Vera Rubin and does not say what goes in "
            "each bay, so which bay holds which network card is this "
            "model's choice. NVIDIA says building one of these trays "
            "takes five minutes, where the tray before it took nearly two "
            "hours. (NVIDIA has given other numbers too, from an hour and "
            "a half to 'hours' for the old tray and as little as one "
            "minute for the new one.) The picture also shows what is "
            "outside the tray: the rack's power bar, its cooling pipes "
            "and its bundle of link cables at the back, and network "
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
            "midplane, a circuit board across the middle that modules "
            "plug straight into, so there are no cables inside the tray. "
            "The layout follows the example fanless tray in NVIDIA's MGX "
            "1.2 specification: two superchip modules at the rear, each "
            "with two GPUs and one CPU, one manifold and midplane "
            "assembly in the middle, and three front bays. The front "
            "bays hold eight network cards and a data processing unit "
            "(NVIDIA's counts; which bay holds which is the twin's "
            "choice). Every module makes two joins to the assembly, one "
            "for signals and one for cooling liquid. NVIDIA says the "
            "design cut assembly from nearly two hours to five minutes. "
            "Outside the tray, the drawing shows the rack's busbar, "
            "coolant manifold and NVLink spine at the rear and the "
            "network cables at the front. Cables remain there; the zero "
            "is about the tray. NVIDIA first announced the rack as NVL144 "
            "and ships it as NVL72."
        ),
        standard=(
            "One compute tray of the NVIDIA Vera Rubin NVL72, drawn from "
            "above with the front at the left. The rack carries 72 Rubin "
            "GPUs and 36 Vera CPUs in 18 compute trays beside 9 NVLink "
            "switch trays. NVIDIA rebuilt the tray around a PCB midplane "
            "and describes the result as 'cable-free, hose-free, and "
            "fanless'. The part list drawn here follows the example "
            "fanless compute tray in the MGX 1.2 rack and trays "
            "specification that NVIDIA contributed to the Open Compute "
            "Project in October 2026 (section 5.5, Figure 20). Behind "
            "the faceplate are three front bays, Bay B, Bay C and Bay B. "
            "Across the middle, where an air-cooled tray keeps its fans, "
            "is one manifold and midplane assembly. At the rear are two "
            "host processor modules, here the two Vera Rubin superchip "
            "modules, each two GPUs and one CPU. Every module blind-mates "
            "to the assembly twice: an IO connector for data and "
            "management signals, and a quick disconnect for liquid, "
            "because the front bays are liquid cooled as well. The "
            "specification does not name Vera Rubin and says module "
            "designs are outside it. So the eight ConnectX-9 SuperNICs "
            "and one BlueField-4 DPU are NVIDIA's counts from its own "
            "pages, and their division among the three bays (four, one "
            "DPU, four) is the twin's. Until December 2026 this twin drew "
            "eleven single-card front slots, a coolant rail between the "
            "superchips, and separate storage, management and power "
            "modules. The specification contradicted the first two and "
            "no source supported the rest, and the drawing was rebuilt. "
            "NVIDIA's claim is assembly in five minutes against nearly "
            "two hours for the Blackwell tray; its other statements run "
            "from 'more than 1.5 hours' to 'hours' for the old tray and "
            "down to 'one minute' for the new one. The drawing keeps the "
            "rest of the picture in view: the rack's busbar, coolant "
            "manifold and NVLink spine sit outside the tray at the rear, "
            "the spine alone holding 5,000 copper cables, and nine "
            "network cables plug into the faceplate. The twin counts "
            "every join and reports the tray's internal cables as a "
            "number derived from that ledger. One path is left out "
            "because it is not published: how power gets from the busbar "
            "clip to the modules. The rack was announced in March 2025 "
            "as Vera Rubin NVL144, counting GPU dies; the shipping name, "
            "Vera Rubin NVL72, counts GPU packages."
        ),
        technical=(
            "Vera Rubin NVL72 compute tray, top-down, front at x = 0. "
            "Rack: 72 Rubin GPUs, 36 Vera CPUs, 18 compute trays, 9 "
            "NVLink switch trays. Part list per the MGX 1.2 example "
            "fanless tray (OCP, section 5.5, Figure 20): 2 HPMs (the "
            "superchip modules, 2 GPUs + 1 CPU each), 1 manifold and "
            "midplane assembly, 3 front bays (Bay B 130 mm, Bay C 164 mm, "
            "Bay B 130 mm). Bay contents: 8 ConnectX-9 and 1 BlueField-4 "
            "(NVIDIA), split 4 / DPU / 4 (the twin's). Ledger: 5 IO blind "
            "mates and 5 liquid blind mates to the assembly, 4 rack-side "
            "edge mates, 9 faceplate cables. Internal cables are counted "
            "from the ledger's joins. Not counted: the busbar-clip to "
            "module power path (unpublished). The specification does not "
            "name Vera Rubin. The spine holds 5,000 copper cables. "
            "Formerly announced as NVL144."
        ),
        expert=(
            "VR NVL72 compute tray on the MGX 1.2 example layout: 2 HPMs, "
            "manifold and midplane assembly, 3 front bays. 5 IO + 5 "
            "liquid blind mates, 0 internal cables (ledgered). Edge: "
            "busbar, 2 NVLink, coolant; 9 faceplate cables. Power path in "
            "tray uncounted. Spine about 5,000 cables. Ex-NVL144."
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
            label="Open Compute Project — MGX Accelerated Computing Rack and Trays Design Specification, revision 1.2.0 (NVIDIA, effective October 6, 2026): section 5.5 and Figure 20, the example fanless compute tray this twin's part list follows: two HPMs, a manifold and midplane assembly, front bays Bay B, Bay C, Bay B, blind-mate quick disconnects to modules and to the rack manifold; 5,000 A busbar, 250 kW. It does not name Vera Rubin and does not include module designs",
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
        "in the rack, and then through a repair. First the middle part "
        "goes in. It holds a circuit board called the midplane and the "
        "pipework for the cooling liquid. Then each other part slides in "
        "until it plugs into that one: two big processor boards from the "
        "back, and three parts into the bays at the front. Nobody plugs "
        "in a cable or fits a hose. Next comes the slowest step, testing "
        "every joint, because these joints are hidden and cannot be "
        "checked by eye. Then the tray slides into the rack, the network "
        "cables are plugged into its front, and it goes to work. Later a "
        "network card fails and the front part that holds it is swapped. "
        "Watch two counters. Cables inside the tray stays at zero. "
        "Beside it is what the same parts would need if they were joined "
        "the older way, and that climbs to 10 cables and 10 hoses. The "
        "parts list comes from a drawing NVIDIA published. The times on "
        "the clock are this model's own and are not NVIDIA's."
    ),
    plain=(
        "The trace builds one Vera Rubin NVL72 compute tray, puts it in "
        "the rack, and later replaces one front bay module. Each module "
        "slides in and blind-mates to the manifold and midplane assembly, "
        "once for signals and once for liquid: no cable is routed and no "
        "hose is fitted. The longest step is the test of every mate, "
        "since a blind joint cannot be inspected by eye. The counter to "
        "watch is cables inside the tray, which is counted from the list "
        "of joins and stays at zero. A second counter shows what the "
        "same modules would need if each signal link were a separate "
        "cable and each liquid join a pair of hoses. NVIDIA's claim is "
        "five minutes of assembly against nearly two hours for the tray "
        "it replaces; the model's own clock is illustrative."
    ),
    standard=(
        "The trace assembles one Vera Rubin NVL72 compute tray, inserts "
        "it in the rack, runs it, and then services it: a ConnectX-9 "
        "fails and the front bay module that carries it is replaced. It "
        "keeps a ledger of every join the drawing stands for. The part "
        "list is the example fanless tray in NVIDIA's MGX 1.2 "
        "specification: one manifold and midplane assembly, two "
        "superchip modules and three front bay modules, six parts. Each "
        "of the five modules blind-mates to the assembly twice, once "
        "for IO and management signals and once for liquid, 10 internal "
        "mates in all, none of them a cable or a hose. Internal cables "
        "in the tray is counted from that ledger and reads zero on every "
        "step. Beside it runs a counterfactual: the same modules joined "
        "the older way, one cable for each data and management link and "
        "two hoses per liquid join, which comes to 10 cables and 10 "
        "hoses. That model is the twin's and is not a reconstruction of "
        "the Blackwell tray, for which NVIDIA's own figure is 43 cables. "
        "It is a low count for two reasons the twin can name: it counts "
        "one cable per module where a bay holding four cards would need "
        "more, and it counts no power wiring, because the specification "
        "does not describe the tray's power path. The times are "
        "illustrative. Their three constants were fitted to an earlier, "
        "longer part list and were not refitted, so the model's 120 "
        "seconds and 2,470 seconds are not NVIDIA's five minutes and "
        "'more than 1.5 hours'. The longest stage is the test of every "
        "mate. NVIDIA has not published the tray's test procedure, so "
        "that stage is the twin's reading of what a blind joint costs."
    ),
    technical=(
        "Kit, manifold and midplane assembly, 2 superchip modules, 3 "
        "front bay modules (10 internal blind mates: 5 IO, 5 liquid), "
        "test (max dwell), insert (4 edge mates), 9 faceplate cables, "
        "run, fault in bay-left, service, returned. "
        "internalCablesInTray == 0 on every step, counted from the "
        "ledger; counterfactual 10 cables + 10 hoses from the same "
        "ledger under the cabled design. Part list per MGX 1.2 Figure "
        "20; bay contents and the time constants are the twin's "
        "(120 s and 2,470 s, not fitted to any NVIDIA figure); test "
        "duration illustrative."
    ),
    expert=(
        "Assemble 6 parts, 10 blind mates, test, insert, cable the "
        "faceplate, run, swap bay-left. Internal cables 0 (ledgered); "
        "counterfactual 10 + 10 hoses. Cost sits in test."
    ),
)


# --- Isometric view (future_enhancements/15) -------------------------------
# ``z`` is how far a part's underside sits above the tray floor and
# ``height`` how tall it is drawn, both in this map's own units. They exist
# so the optional isometric view can extrude and explode the tray.
# ILLUSTRATIVE, not measured: the specification's drawings were not read
# for heights. They keep the order right (the manifold and midplane assembly
# stands taller than the modules that mate to it; the manifold run is drawn
# as its own level above the boards so exploding the view lifts it clear).
# The view says so wherever it is shown.
_DEPTH: dict[str, tuple[float, float]] = {
    "fabric": (0, 2), "midplane": (0, 5), "superchip-a": (0, 2.5),
    "superchip-b": (0, 2.5), "busbar-clip": (0, 2), "manifold": (4, 1.2),
    "rack-spine": (0, 5), "rack-coolant": (0, 5), "rack-busbar": (0, 5),
    "bay-left": (0, 3), "bay-center": (0, 3), "bay-right": (0, 3),
}


def _with_depth(region):
    z, height = _DEPTH[region.id]
    return region.model_copy(update={"z": z, "height": height})


ANATOMY = ANATOMY.model_copy(update={"regions": [_with_depth(r) for r in ANATOMY.regions]})
