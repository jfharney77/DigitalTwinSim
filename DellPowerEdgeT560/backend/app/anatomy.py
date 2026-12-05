"""Tower anatomy data: a PowerEdge T560 standing in an office, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is from the side with the panel off, front at the left, on a
100 x 52 canvas. Inside the chassis, front to rear: the drive bay, the front
PERC controller behind its backplane, eight fans in a wall, the board with
two processors and four banks of memory, and a rear column with the two
power supplies at the top, then the iDRAC9 port, the network ports, six PCIe
slots and the BOSS-N1 boot module.

What makes this drawing different from the rack servers' is what is drawn
outside the chassis. A rack server's floorplan stops at its sheet metal,
because the room around it is somebody else's design. A tower's does not:
the office is part of the machine. So the map has three regions that are the
building, not the server: the room's air in front of the intake, the room's
air behind the exhaust, and one wall socket.

The geometry lessons, all pinned by tests: the only things outside the
chassis are the room and one socket; the socket is the smallest thing drawn;
the fan wall spans everything between the drives and the board, so all the
air passes through it; the supplies sit at the rear beside the socket; and
air enters from and returns to the same kind of region, with nothing
between the server and the room.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
TOWER_ILLO = Photo(
    url="/t560-office.svg",
    caption=(
        "The tower in an office, schematically: room air in at the front and "
        "back out at the rear, and one wall socket feeding two supplies."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

_FAN_DESC = L(
    standard=(
        "One of eight hot-swap fans. StorageReview's review describes them "
        "running down the centerline of the chassis, between the drives and the "
        "board, which is how they are drawn. Dell offers two grades, Standard "
        "(STD) and High Performance (HPR), and its thermal matrix decides how "
        "many of which a build needs: four standard fans are enough for "
        "processors up to 185 W, eight give redundancy against one failing, and "
        "GPUs above 75 W need the high-performance kind. The fans are where the "
        "sound comes from. Their speed follows the temperature of the air "
        "coming in and of the parts they cool, which is why the same server is "
        "louder in a warm room. Which fan set Dell's quietest acoustic test "
        "used is not stated; the trace assumes eight standard fans."
    ),
    novice=(
        "One of eight fans, each of which can be replaced while the server "
        "runs. They sit in a row down the middle of the case, between the "
        "drives at the front and the main board behind. Dell sells a standard "
        "kind and a stronger kind, and it publishes a table that says how many "
        "of which a given set of parts needs. Lower-power processors need only "
        "four standard fans. Eight means one can fail and the server carries "
        "on. Larger graphics cards need the stronger kind. The fans are where "
        "the noise comes from. They turn faster as the air coming in, and the "
        "parts they cool, get warmer. That is why the same server is louder in "
        "a warm room. The trace assumes eight standard fans."
    ),
    expert=(
        "One of eight hot-swap fans on the chassis centerline (per "
        "StorageReview). STD or HPR by the thermal matrix: four STD to 185 W, "
        "eight for N+1, HPR for GPUs above 75 W. Speed follows inlet and "
        "component temperature. The fan set of Dell's quietest acoustic build "
        "is unstated; the trace assumes eight STD."
    ),
)

_DIMM_DESC = L(
    standard=(
        "One of four banks of four DDR5 slots, sixteen in all, eight per "
        "processor: one slot on each of a processor's eight memory channels. "
        "Dell lists registered ECC modules (RDIMMs) at up to 4,800 MT/s "
        "(megatransfers per second) with 4th Generation Xeon Scalable "
        "processors and 5,600 MT/s modules for the 5th Generation. The quietest "
        "build Dell tested fits eight 16 GB modules. Capacity has an acoustic "
        "price: the guide says modules of 96 GB and above need the "
        "high-performance fans."
    ),
    novice=(
        "One of four groups of four memory slots. There are sixteen slots in "
        "all, eight for each processor. Servers use registered memory modules, "
        "which have an extra chip to steady the signals and can catch and "
        "correct errors in what they store. The quietest build Dell tested has "
        "eight small modules. More memory can mean more noise. The guide says "
        "the largest modules need the stronger fans."
    ),
    expert=(
        "Four DDR5 slots of sixteen, one per channel, eight channels per "
        "processor. RDIMMs at 4,800 MT/s (4th Gen) or 5,600 MT/s (5th Gen). "
        "Quietest build: 8 x 16 GB. Modules of 96 GB and above need HPR fans."
    ),
)

_CPU_DESC = L(
    standard=(
        "One of two Intel Xeon Scalable processors: 4th Generation with up to "
        "32 cores, or 5th Generation with up to 28, at up to 250 W of thermal "
        "design power (TDP) each. The guide names processor TDP as a strong "
        "driver of sound, since a hotter processor needs more air. Dell's "
        "quietest test build uses two 125 W parts; its GPU build uses two "
        "225 W parts. The choice of processor is therefore also a choice about "
        "where the server can stand."
    ),
    novice=(
        "One of the server's two processors, the chips that do the computing. "
        "Each one turns the electricity it uses into heat, up to 250 watts for "
        "the most powerful kind. A hotter processor needs more air blown over "
        "it, so Dell's guide names processor heat as one of the main causes of "
        "noise. The quietest build Dell tested uses two low-power processors, "
        "and the build with graphics cards uses two much hotter ones. So "
        "choosing a processor is partly choosing where the server can stand."
    ),
    expert=(
        "Xeon Scalable, 4th Gen to 32 cores or 5th Gen to 28, up to 250 W TDP. "
        "TDP is a named acoustic driver. Quietest build: 2 x 125 W; GPU build: "
        "2 x 225 W."
    ),
)

_PSU_DESC = L(
    standard=(
        "One of two redundant, hot-swap power supplies at the top rear. Either "
        "can carry the server alone if the build's load fits its rating (1+1 "
        "redundancy). Dell lists eight AC ratings from 600 W to 2,800 W, and "
        "they divide by what a wall socket can feed. The 600 W and 800 W units "
        "give their full rating at 100-120 V. The 1,100 W and 1,400 W units "
        "run there but are derated to 1,050 W. The 2,400 W unit is derated to "
        "1,400 W and draws 16 A doing it, through a heavier C19 cord. The "
        "700 W, 1,800 W and 2,800 W units are high-line only: 200-240 V. The "
        "supplies sense the voltage themselves. Dell notes that two supplies "
        "must be the same wattage; a mismatched second one is not enabled."
    ),
    novice=(
        "One of two power supplies at the top of the back. Either one can run "
        "the server alone, as long as the parts fitted do not need more than "
        "it can give, so one can fail or be replaced without the server "
        "stopping. Dell sells eight sizes, and they fall into groups by what a "
        "wall socket can feed. The two smallest give everything on their label "
        "from an ordinary 120 volt socket. Larger ones work there but give "
        "less than their label says. The largest kinds work only on the higher "
        "voltage, 200 to 240 volts. A supply senses for itself which voltage "
        "it is on. Both supplies must be the same size. Dell notes that a "
        "second one of a different size is not switched on."
    ),
    expert=(
        "1+1 redundant, hot-swap, top rear. Eight AC ratings, 600 W to 2,800 "
        "W. At 100-120 V: 600 and 800 W full; 1,100 and 1,400 W derated to "
        "1,050 W; 2,400 W derated to 1,400 W at 16 A on C19. 700, 1,800 and "
        "2,800 W are high-line only. Auto-sensing. A mismatched second unit is "
        "not enabled."
    ),
)

_ROOM_IN_DESC = L(
    standard=(
        "The office's air, in front of the tower. The fans draw it in through "
        "the front bezel and the drive bay. Dell rates the server for "
        "continuous operation between 10 and 35 °C (the ASHRAE A2 class), and "
        "evaluates its acoustics at 23 °C, give or take 2. The warmer this air "
        "is, the faster the fans turn: Dell's quietest build idles at 4.3 bels "
        "at 25 °C and 5.0 bels at 28 °C. In a data hall this region would be a "
        "cold aisle supplied by the building. Here it is whatever the room "
        "happens to be."
    ),
    novice=(
        "The air of the office, in front of the tower. The fans pull it in "
        "through the front panel and past the drives. Dell allows the server "
        "to run all the time in air between 10 and 35 °C, and it measures the "
        "server's noise at about 23 °C. The warmer this air is, the faster the "
        "fans turn and the louder the server gets. Dell's quietest build is "
        "clearly louder at 28 °C than at 25 °C, even when idle. In a data "
        "centre this space would be a cold aisle, with the building supplying "
        "cooled air to it. Here it is whatever the room happens to be."
    ),
    expert=(
        "Inlet: room air through the bezel and drive bay. Rated 10 to 35 °C "
        "continuous (ASHRAE A2); acoustics evaluated at 23 ± 2 °C. Quietest "
        "build idles at 4.3 bels at 25 °C, 5.0 at 28 °C. No cold aisle: the "
        "room is the supply."
    ),
)

_ROOM_OUT_DESC = L(
    standard=(
        "The office's air, behind the tower. Everything the server draws from "
        "the wall leaves here as heat: 285 W during office hours in this trace "
        "(illustrative), a little under 1,000 BTU per hour. In a data hall "
        "this region would be a hot aisle, and the building would carry the "
        "heat away. In an office it mixes back into the room, and the room's "
        "ordinary ventilation is the only thing that removes it. A tower pushed "
        "against a wall or shut in a cupboard breathes its own exhaust; the "
        "inlet warms, and the fans answer."
    ),
    novice=(
        "The air of the office, behind the tower. All the electricity the "
        "server takes from the wall comes out here as heat. In a data centre "
        "this space would be a hot aisle, and the building would carry the "
        "heat away. In an office the warm air mixes back into the room, and "
        "only the room's ordinary ventilation removes it. A tower pushed "
        "against a wall or shut in a cupboard takes in its own warm air. The "
        "air going in gets warmer, and the fans speed up in answer."
    ),
    expert=(
        "Exhaust: all wall power leaves as heat, 285 W in office hours in this "
        "trace (illustrative), a little under 1,000 BTU/h. No hot aisle: it "
        "recirculates into the room. Against a wall or in a cupboard the inlet "
        "warms and the fans respond."
    ),
)

ANATOMY = TowerAnatomy(
    id="t560",
    name="PowerEdge T560 · two-socket tower server, standing in an office",
    vendor="Dell Technologies",
    form_factor="Tower, two sockets; 4.5U if laid in a rack",
    generation="16th-generation PowerEdge (4th and 5th Gen Intel Xeon Scalable, iDRAC9)",
    year=2023,
    width=100,
    height=52,
    overview=L(
        novice=(
            "A server is a computer that works for many people at once and "
            "is left running day and night. Most are flat boxes that bolt "
            "into racks in a purpose-built room, with heavy electrical "
            "wiring, its own air conditioning and nobody sitting in it, "
            "because the machines are loud. Plenty of places that need a "
            "server have no such room: a dental practice, a shop, a branch "
            "office. This is the server for them. It is a tower, shaped "
            "like a large desktop PC, with two processors, room for "
            "sixteen memory modules and up to twenty-four drives. Without "
            "a server room, two ordinary things set its limits. One is the "
            "wall socket, which can only deliver so much power. The other "
            "is the person at the next desk, who has to live with the "
            "noise of the fans. This simulation follows the server through "
            "one office day and keeps count of both. Dell publishes how "
            "loud the server is in several builds, and the quiet one shown "
            "here is quiet enough for an office. The same model fitted "
            "with its most powerful parts is not, and the tables show that "
            "too."
        ),
        plain=(
            "The T560 is Dell's two-processor tower server: up to two Intel "
            "Xeon Scalable processors, 16 memory slots, up to 24 drives, "
            "six card slots and two redundant power supplies in a "
            "floor-standing case. A tower exists for sites without a "
            "server room, so the limits that matter are an office's: one "
            "wall socket on an ordinary circuit, and the sound a person "
            "sits beside. The trace follows one day of the quietest build "
            "Dell tested and keeps two ledgers, amperes at the wall and "
            "sound power against Dell's five acoustical categories. A "
            "counter of data-hall requirements stays at zero all day. It "
            "is a property of the build, not of the model: Dell's own "
            "guide calls the T560 appropriate for an attended data center "
            "and says lower sound is attainable by configuration."
        ),
        standard=(
            "The PowerEdge T560 is Dell's two-socket tower: 4th or 5th "
            "Generation Intel Xeon Scalable processors, 16 DDR5 slots, up "
            "to 24 drives, six PCIe slots, iDRAC9 and two redundant power "
            "supplies in a chassis 446 mm tall and 200 mm wide (4.5U on "
            "its side). The idea this twin is built around is that a tower "
            "is a server with no data hall under it, so its binding "
            "constraints are the two an office has: an ordinary wall "
            "socket and a person within earshot. Dell publishes both sides "
            "of that. Its supply table shows what 100-120 V does: the "
            "600 W and 800 W units give full output, the 1,100 W and "
            "1,400 W units are derated to 1,050 W, the 2,400 W unit to "
            "1,400 W at 16 A, and three ratings do not run at all. Its "
            "acoustics table shows a quietest tested build at 4.3 bels "
            "idle and 4.4 operating, and a loudest at 8.6. Dell also "
            "publishes five acoustical categories, from table-top in an "
            "office to unattended data center, with sound-power limits. "
            "The trace follows the quiet build through one office day and "
            "computes, on every step, how many things it needs that an "
            "office lacks. The count is zero. Research changed the framing "
            "here: Dell's guide does not call the T560 an office server. "
            "It calls it appropriate for an attended data center and adds "
            "that lower acoustical output is attainable with the right "
            "configuration. So the office is something a T560 is "
            "configured into, and the drawing puts the room and the wall "
            "socket on the map because they are part of the design."
        ),
        technical=(
            "Tower, 2S 4th/5th Gen Xeon Scalable (up to 32/28 cores, 250 W "
            "TDP), 16 DDR5 RDIMM, up to 24 x 2.5-inch or 12 x 3.5-inch, six "
            "PCIe slots (2 Gen5), up to 2 x 300 W double-wide GPUs, iDRAC9, "
            "up to eight hot-swap fans, 2 x PSU 600-2,800 W. Low line: "
            "600/800 W full, 1,100/1,400 W to 1,050 W, 2,400 W to 1,400 W "
            "at 16 A (C19), 700/1,800/2,800 W unavailable. Dell acoustics, "
            "quietest column: LwA,m 4.3 B idle, 4.4 B operating, 5.0 B "
            "idle at 28 °C; loudest 8.6 B. Asserted: standby + host + "
            "peripheral = DC; supplies' inputs sum to wall watts; room "
            "heat = wall watts; wall amperes = watts/volts <= 12 A; "
            "dataHallRequirements, computed from voltage, amperes, "
            "category and room temperature, is 0 on every step and 3 for "
            "Dell's loudest column on a 2,400 W supply. Category placement "
            "is the twin's arithmetic; the T560 guide assigns none."
        ),
        expert=(
            "2S Xeon SP tower, 16 DIMM, 2 x PSU. Near Desk build on 120 V/"
            "15 A: 4.3-5.0 B, <= 2.4 A, dataHallRequirements 0. GPU build: "
            "8.6 B, 2,400 W PSU at 1,400 W/16 A low line."
        ),
    ),
    regions=[
        TowerRegion(
            id="room-intake", kind="room", label="Room air in",
            x=0, y=0, w=6, h=52, description=_ROOM_IN_DESC,
        ),
        TowerRegion(
            id="drive-bay", kind="storage", label="Drive bay",
            x=8, y=2, w=12, h=48,
            description=L(
                standard=(
                    "The front drive bay and its backplane. Dell builds the "
                    "T560 with 8 or 12 large 3.5-inch bays, with 8, 16 or 24 "
                    "small 2.5-inch bays, or with eight of each, the 2.5-inch "
                    "ones NVMe. A full 12-bay machine weighs up to 48 kg. The "
                    "trace's build is the 16-bay chassis with four 10,000 rpm "
                    "SAS drives fitted. Air enters through this bay, so what "
                    "is in it warms everything behind it: the guide notes that "
                    "NVMe drives draw more power than SAS or SATA and pre-heat "
                    "the processors and memory downstream, raising fan speed."
                ),
                novice=(
                    "The front of the tower, where the drives slide in. Dell "
                    "builds the T560 with large bays, small bays, or some of "
                    "each. The build in the trace has sixteen small bays with "
                    "four spinning drives fitted. Air comes into the server "
                    "through this bay, so whatever is in it warms everything "
                    "behind it. The guide notes that the fast flash drives "
                    "called NVMe use more power than the older kinds, and so "
                    "they warm the processors and memory behind them and make "
                    "the fans turn faster. A tower full of large drives is "
                    "heavy, up to 48 kg."
                ),
                expert=(
                    "Front bay and backplane: 8 or 12 x 3.5-inch, 8, 16 or 24 "
                    "x 2.5-inch, or 8 + 8 NVMe; up to 48 kg at 12 bays. Trace "
                    "build: 16-bay, 4 x 10,000 rpm SAS. It is the air inlet, "
                    "so NVMe pre-heats what is downstream and raises fan "
                    "speed."
                ),
            ),
        ),
        TowerRegion(
            id="front-perc", kind="raid", label="Front PERC",
            x=21, y=12, w=3.5, h=28,
            description=L(
                standard=(
                    "The front PERC (PowerEdge RAID Controller): a storage "
                    "controller on a small card that mounts behind the drive "
                    "backplane and reaches the board through its own connector, "
                    "so it uses none of the six card slots. It groups drives into "
                    "RAID sets that survive a drive failing. The quietest "
                    "tested build uses the H345, an entry controller with no "
                    "cache; the larger test builds use the H755."
                ),
                novice=(
                    "The storage controller, which Dell calls a PERC. It is a "
                    "small card that runs the drives and groups them so that "
                    "the data survives if one drive fails. It mounts behind "
                    "the drives and has its own connector to the main board, "
                    "so it uses none of the six card slots. The quietest build "
                    "Dell tested has a basic one. The larger test builds have "
                    "one with memory of its own for faster writing."
                ),
                expert=(
                    "Front PERC behind the backplane on its own connector: no "
                    "PCIe slot used. Quietest build: H345 (entry, no cache). "
                    "Larger test builds: H755."
                ),
            ),
        ),
        *[
            TowerRegion(
                id=f"fan-{i}", kind="cooling", label=f"Fan {i}",
                x=26, y=round(2.5 + 5.9 * (i - 1), 2), w=6, h=5.2,
                description=_FAN_DESC,
            )
            for i in range(1, 9)
        ],
        TowerRegion(
            id="dimm-a", kind="memory", label="DDR5 · 4 slots",
            x=34, y=2, w=36, h=5, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="cpu-1", kind="cpu", label="Xeon · CPU 1",
            x=42, y=8.5, w=20, h=13, description=_CPU_DESC,
        ),
        TowerRegion(
            id="dimm-b", kind="memory", label="DDR5 · 4 slots",
            x=34, y=23, w=36, h=2.75, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="dimm-c", kind="memory", label="DDR5 · 4 slots",
            x=34, y=26.25, w=36, h=2.75, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="cpu-2", kind="cpu", label="Xeon · CPU 2",
            x=42, y=30.5, w=20, h=13, description=_CPU_DESC,
        ),
        TowerRegion(
            id="dimm-d", kind="memory", label="DDR5 · 4 slots",
            x=34, y=45, w=36, h=5, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=72, y=2, w=18, h=6, description=_PSU_DESC,
        ),
        TowerRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=72, y=9, w=18, h=6, description=_PSU_DESC,
        ),
        TowerRegion(
            id="idrac", kind="management", label="iDRAC9",
            x=72, y=17, w=18, h=5,
            description=L(
                standard=(
                    "iDRAC9 (integrated Dell Remote Access Controller): a "
                    "small management computer on the system board with its "
                    "own network port at the rear. It runs on standby power "
                    "whenever a cord is in, with the server on or off, and "
                    "gives an administrator a remote console, power control, "
                    "sensor readings and alerts. In an office this matters "
                    "more than in a data hall, because the person who looks "
                    "after the server is usually somewhere else. It also holds "
                    "the settings that trade sound against performance: the "
                    "thermal profile and, on products that support it, a "
                    "sound cap that limits acoustic output by giving up some "
                    "processor performance. The iDRAC twin in this repo follows its "
                    "boot."
                ),
                novice=(
                    "A small management computer on the server's main board, "
                    "with its own network socket at the back. Dell calls it "
                    "iDRAC9. It is awake whenever a power cord is plugged in, "
                    "whether the server is on or off. Through it an "
                    "administrator somewhere else can see the server's screen, "
                    "switch it on and off, read its sensors and receive "
                    "warnings. That matters more in an office than in a data "
                    "centre, because the person who looks after the server is "
                    "usually not in the building. It also keeps the settings "
                    "that decide between quiet and speed. One of those, on "
                    "products that have it, is a cap on noise that the server "
                    "keeps by holding its processors back. The iDRAC twin in "
                    "this project follows it starting up."
                ),
                expert=(
                    "iDRAC9 on standby power with a dedicated rear port: "
                    "remote console, power control, sensors, alerts. Holds the "
                    "thermal profile and, where supported, the sound cap. See "
                    "the iDRAC twin for its boot."
                ),
            ),
        ),
        TowerRegion(
            id="lom-ocp", kind="network", label="LOM + OCP 3.0",
            x=72, y=23, w=18, h=5,
            description=L(
                standard=(
                    "Networking: two 1 GbE ports on the board (LOM, LAN on "
                    "motherboard) and one OCP 3.0 slot, the Open Compute "
                    "Project's standard small network card. The quietest "
                    "tested build carries a two-port 10 GbE OCP card. Faster "
                    "cards cost sound: the guide lists a 25 GbE card among the "
                    "parts that raise acoustic output at idle and under load."
                ),
                novice=(
                    "The network connections. Two sockets are built into the "
                    "main board. One more slot takes a small network card of a "
                    "standard shape called OCP 3.0. The quietest build Dell "
                    "tested has a card there with two faster ports. Faster "
                    "cards than that cost noise. The guide lists a 25 gigabit "
                    "card among the parts that make the server louder, both "
                    "idle and working."
                ),
                expert=(
                    "2 x 1 GbE LOM plus one OCP 3.0 slot. Quietest build: "
                    "two-port 10 GbE OCP. A 25 GbE card is a listed acoustic "
                    "dependency, idle and operating."
                ),
            ),
        ),
        TowerRegion(
            id="slots", kind="expansion", label="PCIe slots · 6",
            x=72, y=29, w=18, h=14,
            description=L(
                standard=(
                    "Six PCIe card slots: two Gen5 and four Gen4. With GPU "
                    "risers two of them take double-wide accelerators of up "
                    "to 300 W each; without, the server takes up to six "
                    "single-wide 75 W cards. StorageReview tested one with "
                    "five NVIDIA L4 cards. In the trace these slots are empty "
                    "and stay dark, and that is a large part of why the build "
                    "is quiet. Dell's GPU test configuration, two double-wide "
                    "GPUs on 2,400 W supplies, sits at the other end of its "
                    "acoustics table."
                ),
                novice=(
                    "Six slots for expansion cards. With extra brackets called "
                    "risers, two of them can hold large graphics cards of up "
                    "to 300 watts each. Without the risers the server holds up "
                    "to six small cards of 75 watts. In the trace the slots "
                    "are empty and stay dark on the map, and that is a large "
                    "part of why this build is quiet. Dell's test build with "
                    "two large graphics cards is at the opposite end of its "
                    "noise table."
                ),
                expert=(
                    "Six PCIe slots, 2 Gen5 and 4 Gen4. Two double-wide 300 W "
                    "GPUs on risers, or six single-wide 75 W (StorageReview "
                    "ran five NVIDIA L4). Empty in the trace, which is much of "
                    "why it is quiet; the 2-GPU, 2,400 W configuration is the "
                    "other end of the acoustics table."
                ),
            ),
        ),
        TowerRegion(
            id="boss", kind="boot", label="BOSS-N1",
            x=72, y=44, w=18, h=6,
            description=(
                "The BOSS-N1 (Boot Optimized Storage Subsystem): two M.2 "
                "NVMe drives in a hardware mirror that hold the operating "
                "system, leaving the front bays for data. If one of the "
                "pair fails the server still boots."
            ),
        ),
        TowerRegion(
            id="wall-outlet", kind="outlet", label="Wall",
            x=94, y=2, w=5, h=5,
            description=L(
                standard=(
                    "One wall socket on an ordinary office circuit: in this "
                    "trace 120 V on a 15 A breaker, the North American norm. "
                    "By common wiring practice a load that runs for hours "
                    "should stay under 80% of the breaker, which is 12 A, "
                    "about 1,440 W, and that is shared with whatever else is "
                    "on the circuit. This small socket is the whole of the "
                    "server's power infrastructure. A data hall would give a "
                    "rack two separate feeds at 208 V or more, often three-"
                    "phase; the Physics Rack Power app in this repo models "
                    "that. Dell's supply table shows what the socket costs: "
                    "nothing for a 600 W build, 350 W of a 1,400 W supply, "
                    "and the 1,800 W and 2,800 W supplies entirely. Where "
                    "offices are wired at 230 V the same socket is already "
                    "high line and most of this constraint goes away."
                ),
                novice=(
                    "One ordinary wall socket. In this trace it is the North "
                    "American kind: 120 volts, on a breaker that cuts the "
                    "power above 15 amps. By common practice, something that "
                    "runs for hours should stay under 80% of the breaker. That "
                    "is 12 amps, or about 1,440 watts, and the server shares "
                    "it with whatever else is on the same circuit. This one "
                    "socket is everything the server has by way of power "
                    "supply from the building. A data centre would give a rack "
                    "two separate, higher-voltage feeds, which the Physics "
                    "Rack Power app in this project models. Dell's table shows "
                    "what the ordinary socket costs. A small power supply "
                    "loses nothing. A 1,400 watt supply loses 350 watts of its "
                    "output. The largest kinds will not run at all. In "
                    "countries where offices are wired at 230 volts, most of "
                    "this limit goes away."
                ),
                expert=(
                    "One 120 V socket on a 15 A breaker: 12 A continuous by "
                    "common practice, about 1,440 W, shared. The server's "
                    "whole power infrastructure; a data hall would give two "
                    "feeds at 208 V or more (see Physics Rack Power). Cost per "
                    "Dell's table: nothing at 600 W, 350 W of a 1,400 W "
                    "supply, and the 1,800 W and 2,800 W units entirely. At "
                    "230 V the socket is already high line."
                ),
            ),
        ),
        TowerRegion(
            id="room-exhaust", kind="room", label="Room air out",
            x=94, y=9, w=6, h=43, description=_ROOM_OUT_DESC,
        ),
    ],
    stats=[
        Stat(label="Processors", value="2x Intel Xeon Scalable: 4th Gen up to 32 cores, 5th Gen up to 28; up to 250 W TDP"),
        Stat(label="Memory", value="16 DDR5 RDIMM slots, up to 5,600 MT/s modules (5th Gen)"),
        Stat(label="Drives", value="Up to 12 x 3.5-inch, 24 x 2.5-inch, or 8 x 3.5-inch + 8 x 2.5-inch NVMe"),
        Stat(label="Expansion", value="Six PCIe slots (2 Gen5, 4 Gen4); up to 2 x 300 W double-wide or 6 x 75 W single-wide GPUs"),
        Stat(label="Power", value="Two redundant hot-swap supplies, 600 W to 2,800 W AC"),
        Stat(label="At 100-120 V", value="600/800 W full; 1,100/1,400 W give 1,050 W; 2,400 W gives 1,400 W at 16 A; 700/1,800/2,800 W do not run"),
        Stat(label="Sound, quietest tested build", value="4.3 B idle, 4.4 B operating, 5.0 B idle at 28 °C (Dell)"),
        Stat(label="Sound, loudest tested build", value="5.7 B idle, 8.6 B operating (Dell)"),
        Stat(label="Cooling", value="Up to eight hot-swap fans, Standard or High Performance; air only"),
        Stat(label="Room", value="10-35 °C continuous (ASHRAE A2); acoustics evaluated at 23 ± 2 °C"),
        Stat(label="Management", value="iDRAC9 with a dedicated port"),
        Stat(label="Size and weight", value="446 x 200 x 660.6 mm without feet or bezel; up to 48 kg"),
    ],
    photo=TOWER_ILLO,
    sources=[
        SourceLink(
            label="Dell: PowerEdge T560 Technical Guide, Rev. A04, December 2024 (acoustics table, tested configurations, PSU ratings and low-line derating, thermal matrix, dimensions)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-t560-technical-guide.pdf",
        ),
        SourceLink(
            label="Dell: PowerEdge T360 Technical Guide, Rev. A03, April 2024 (Dell's five acoustical categories and their sound-power limits), mirrored copy",
            url="https://edshop.edsystem.cz/fileshare/products/datasheet/del/poweredge-t360-technical-guide(757281).pdf",
        ),
        SourceLink(
            label="StorageReview: Dell PowerEdge T560 tower server review, November 2023 (fan layout, GPU test, office positioning)",
            url="https://www.storagereview.com/review/dell-poweredge-t560-tower-server-review",
        ),
        SourceLink(
            label="Dell support: PowerEdge servers by generation (lists the T560 among tower models)",
            url="https://www.dell.com/support/kbdoc/en-us/000137343",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
DAY_INTRO_TITLE = L(
    novice="One day in the life of a server that lives in an office",
    plain="A tower server's day beside a desk, on one wall socket",
    standard="A day in an office: what a tower server asks of the building",
    technical="T560 office day: wall amperes, sound power, and four requirement tests",
    expert="T560 office-day trace",
)

DAY_INTRO = L(
    novice=(
        "Most servers live in special rooms with heavy wiring and loud air "
        "conditioning. This one stands beside a desk. So it has to manage "
        "with what an office has: an ordinary wall socket, ordinary room "
        "air, and a person nearby who would like some quiet. Play the day "
        "and watch two things: how much of the socket's power the server "
        "uses, and how loud it is. The counter called data-hall "
        "requirements adds up everything the server needs that an office "
        "does not have. For this build it stays at zero."
    ),
    plain=(
        "A tower server has no server room, so its limits are the office's: "
        "one 120 V, 15 A socket and the sound a person sits beside. The "
        "trace follows the quietest build Dell tested through a day: "
        "plugged in, powered on, idle, eight hours of work, a warm evening, "
        "a pulled cord. Amperes come from the watts on each step; sound "
        "figures are Dell's and are placed in Dell's acoustical categories. "
        "Data-hall requirements, computed from both, stays at zero."
    ),
    standard=(
        "A rack server is designed for a room built around it. A tower is "
        "the server for a site with no such room, so the constraints that "
        "bind are an ordinary branch circuit and a person within earshot. "
        "The trace follows Dell's quietest tested T560 build through one "
        "office day and keeps two ledgers: amperes at a 120 V, 15 A socket, "
        "and Dell's declared sound power judged against Dell's five "
        "acoustical categories. dataHallRequirements is computed from them "
        "on every step and is zero throughout. Dell's own tables, shown "
        "under the drawing, carry builds of the same server for which it "
        "is not. Play the trace and watch each stage light the hardware it "
        "runs on."
    ),
    technical=(
        "One office day of Dell's Near Desk T560 build on a 120 V/15 A "
        "circuit: standby, power-on, POST, idle (4.3 B), eight hours "
        "operating (4.4 B, max dwell), idle at 28 °C (5.0 B), cord pull on "
        "1+1 supplies, settle. Ledgers: standby + host + peripheral = DC; "
        "supply inputs sum to wall watts = room heat; amperes = watts / "
        "volts against 12 A continuous. dataHallRequirements counts four "
        "tests (voltage, amperes, category, room temperature) and is 0. "
        "Sound figures and PSU ratings are Dell's; watts and times are "
        "illustrative."
    ),
    expert=(
        "Near Desk T560 on 120 V/15 A: <= 2.4 A, 4.3-5.0 B, categories "
        "1-2, dataHallRequirements = 0. Watts illustrative."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# The two power cords, for the moving markers on the office-day page: the
# wall socket to each supply, along the cords the map already draws. Each
# cord has its own trace field, so when cord A is pulled its markers stop
# and cord B's speed up: ``supply_a_watts`` falls to zero and
# ``supply_b_watts`` takes the whole load. The cords run through the gap
# between the supplies and the socket, so no marker crosses a label.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}


def _cord(supply_id: str, letter: str, field: str) -> FlowPath:
    outlet, supply = _R["wall-outlet"], _R[supply_id]
    return FlowPath(
        id=f"cord-{letter.lower()}", kind="power",
        label=f"Cord {letter}, wall socket to supply {letter}",
        rate_field=field, unit="W",
        points=[
            (outlet.x, outlet.y + outlet.h / 2),
            (supply.x + supply.w, supply.y + supply.h / 2),
        ],
    )


ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    _cord("psu-1", "A", "supply_a_watts"),
    _cord("psu-2", "B", "supply_b_watts"),
]})
