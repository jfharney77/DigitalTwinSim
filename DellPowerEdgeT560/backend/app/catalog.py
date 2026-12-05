"""Component catalog for the PowerEdge T560 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the anatomy's
regions via ``region_ids`` so the UI can light up where an option physically
lives. Copy is written for a technically skilled reader new to the product:
Dell vocabulary (PERC, BOSS, OCP, LOM, iDRAC, RDIMM, HLAC) is spelled out on
first use. Counts, ratings and sound figures are from Dell's PowerEdge T560
Technical Guide (see anatomy.py); the category limits are from Dell's T360
guide. The first two categories are not Dell parts at all: they are the room
and the wall, which for a tower are part of the configuration."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 9)]
_DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="placement",
        name="Where it stands",
        blurb=L(
            standard=(
                "The first decision is not a part. It is the room, because the "
                "room sets how loud the server may be."
            ),
            novice=(
                "The first thing to decide is not which parts go in the "
                "server. It is which room the server will stand in. The room "
                "decides how much noise the server is allowed to make, and the "
                "noise limit decides much of the rest."
            ),
            expert=(
                "The room comes first: it sets the acoustic limit."
            ),
        ),
        limits="Dell acoustical categories 1-5; 10-35 °C continuous operation (ASHRAE A2)",
        region_ids=["room-intake", "room-exhaust"],
        options=[
            CatalogOption(
                id="beside-a-desk",
                name="Beside a desk",
                summary=(
                    "On the floor next to someone who works there all day: "
                    "Dell's category 2, or category 1 for the quietest builds."
                ),
                details=L(
                    standard=(
                        "Dell's acoustical category 2, floor-standing in an "
                        "office, is defined as a product sitting next to a "
                        "user's feet whose noise should not annoy or interfere "
                        "with thought or a phone call. Its sound-power limits "
                        "are 5.1 bels idle and 5.4 operating; category 1, "
                        "table-top, is 4.7 and 5.0. Dell's quietest tested T560 "
                        "column (4.3 and 4.4 bels) is inside category 1 by this "
                        "twin's arithmetic, and the trace follows that build. "
                        "The placement holds only while the room stays cool: "
                        "the same build idles at 5.0 bels at 28 °C. Leave "
                        "space behind the tower, since its exhaust returns to "
                        "the room it breathes from."
                    ),
                    novice=(
                        "Dell sorts places a server might stand into numbered "
                        "categories by how much noise is acceptable there. "
                        "Category 2 is a machine on the floor of an office, "
                        "next to someone's feet, and the rule is that its "
                        "noise should not annoy that person or get in the way "
                        "of thinking or a phone call. Category 1, a machine on "
                        "a table, is stricter still. Noise is measured here in "
                        "bels, and a lower number is quieter. The quietest "
                        "T560 build that Dell tested is quiet enough for "
                        "category 1 by this twin's arithmetic, and the trace "
                        "follows that build. This only holds while the room "
                        "stays cool. In a warmer room the fans speed up, and "
                        "the same build becomes noticeably louder even when "
                        "idle. Leave space behind the tower too, because the "
                        "warm air it blows out goes back into the room it "
                        "takes air from."
                    ),
                    expert=(
                        "Category 2 (floor-standing, office): 5.1 bels idle, "
                        "5.4 operating. Category 1 (table-top): 4.7 and 5.0. "
                        "Dell's quietest tested column, 4.3 and 4.4, is inside "
                        "category 1 by this twin's arithmetic and is the "
                        "trace's build. Holds only at cool inlet: 5.0 bels "
                        "idle at 28 °C. Leave clearance behind for exhaust."
                    ),
                ),
            ),
            CatalogOption(
                id="closet-or-shared-space",
                name="A ventilated closet or shared space",
                summary=(
                    "Near nobody in particular: Dell's category 3, general "
                    "use space."
                ),
                details=L(
                    standard=(
                        "Category 3 covers laboratories, schools, open-plan "
                        "areas and small ventilated closets, where a few "
                        "products run near people but not beside one person. "
                        "The limits rise to 5.5 bels idle and 5.8 operating, "
                        "which admits Dell's Mainstream and Feature Rich test "
                        "columns comfortably. The word that matters is "
                        "ventilated. A closet is a small room, and every watt "
                        "the server draws becomes heat in it. A few hundred "
                        "watts with the door shut will raise the inlet "
                        "temperature until the fans, and the sound, rise to "
                        "meet it."
                    ),
                    novice=(
                        "Category 3 is for places where people are nearby but "
                        "nobody sits right beside the machine: laboratories, "
                        "schools, open-plan areas and small closets that have "
                        "ventilation. More noise is allowed there, which makes "
                        "room for larger builds than the quietest one. The "
                        "word to notice is ventilation. A closet is a very "
                        "small room, and all the electricity a server uses "
                        "turns into heat inside it. With the door shut, a few "
                        "hundred watts will warm the air going into the "
                        "server. The fans then speed up to cope, and the noise "
                        "goes up with them."
                    ),
                    expert=(
                        "Category 3, general use space including small "
                        "ventilated closets: 5.5 bels idle, 5.8 operating, "
                        "which admits Dell's Mainstream and Feature Rich "
                        "columns. Unventilated, a few hundred watts raises "
                        "inlet temperature, fan speed and sound."
                    ),
                ),
            ),
            CatalogOption(
                id="equipment-room",
                name="An equipment room",
                summary=(
                    "A room people do not sit in: what Dell's guide says the "
                    "T560 is appropriate for, and what the loud builds need."
                ),
                details=L(
                    standard=(
                        "Dell's guide describes the T560 as appropriate for an "
                        "attended data center environment, category 4, with "
                        "limits of 6.9 bels idle and 7.1 operating. A build "
                        "with double-wide GPUs goes past even that: the loudest "
                        "tested column reaches 8.6 bels operating, above the "
                        "7.7 bels of category 5, unattended data center. Laid "
                        "on its side the chassis occupies 4.5U of a rack. The "
                        "guide read for this twin does not describe a rack "
                        "conversion kit, so the twin makes no claim about one."
                    ),
                    novice=(
                        "Dell's guide says the T560 is suited to category 4, a "
                        "room for equipment where people come and go but do "
                        "not sit. A build with two large graphics cards is "
                        "louder than even that allows. The loudest build Dell "
                        "measured is noisier than the limit for category 5, a "
                        "data centre with nobody in it. Laid on its side, the "
                        "tower takes 4.5 units of height in an equipment rack. "
                        "The guide read for this twin does not describe a kit "
                        "for mounting it in a rack, so the twin claims nothing "
                        "about one."
                    ),
                    expert=(
                        "Category 4, attended data center: 6.9 bels idle, 7.1 "
                        "operating (what Dell's guide calls the T560 "
                        "appropriate for). The double-wide GPU column reaches "
                        "8.6 operating, above category 5's 7.7. 4.5U on its "
                        "side; no rack kit is described in the guide read, so "
                        "none is claimed."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="circuit",
        name="The wall",
        blurb=L(
            standard=(
                "What the building's wiring can deliver decides which power "
                "supplies are worth fitting."
            ),
            novice=(
                "The wiring in the wall can only deliver so much electricity. "
                "That limit decides which of the server's power supplies are "
                "worth buying."
            ),
            expert=(
                "The branch circuit decides which supplies are worth fitting."
            ),
        ),
        limits="One branch circuit; 12 A continuous on a 15 A breaker (North American practice, not a Dell figure)",
        region_ids=["wall-outlet"],
        options=[
            CatalogOption(
                id="office-120v-15a",
                name="An ordinary 120 V, 15 A socket",
                summary=(
                    "The North American office default, and the circuit the "
                    "trace runs on: about 1,440 W continuous, shared."
                ),
                details=L(
                    standard=(
                        "Dell calls 100-120 V low line. A 15 A breaker loaded "
                        "to 80% for continuous use carries 12 A, about 1,440 W "
                        "at 120 V, and the server shares it with anything else "
                        "on the same circuit. At low line Dell's 600 W and "
                        "800 W supplies give full output, the 1,100 W and "
                        "1,400 W supplies give 1,050 W, and the 2,400 W supply "
                        "gives 1,400 W while drawing up to 16 A, more than this "
                        "circuit carries. The 12 A figure is electrical-code "
                        "practice; local rules vary and an electrician decides."
                    ),
                    novice=(
                        "This is the ordinary wall socket of a North American "
                        "office. It is protected by a breaker that cuts the "
                        "power above 15 amps. For a load that runs all day the "
                        "usual practice is to stay under 80% of that, which is "
                        "12 amps, or about 1,440 watts. The server shares that "
                        "with anything else plugged into the same circuit. "
                        "Dell calls this lower voltage low line. On it the two "
                        "smallest power supplies still give everything on "
                        "their label. The larger ones give less than their "
                        "label says, and the biggest would need more current "
                        "than this circuit carries. The 12 amp figure comes "
                        "from electrical practice and not from Dell. Local "
                        "rules differ, and an electrician decides."
                    ),
                    expert=(
                        "Low line (100-120 V). 15 A breaker at 80% continuous: "
                        "12 A, about 1,440 W, shared. 600 W and 800 W supplies "
                        "give full output; 1,100 W and 1,400 W give 1,050 W; "
                        "2,400 W gives 1,400 W at up to 16 A, beyond this "
                        "circuit. The 12 A figure is code practice, not "
                        "Dell's."
                    ),
                ),
            ),
            CatalogOption(
                id="office-230v",
                name="An ordinary 230 V socket",
                summary=(
                    "Where offices are wired at 220-240 V the wall is "
                    "already high line and the derating disappears."
                ),
                details=L(
                    standard=(
                        "Dell rates every AC supply for the T560 at its full "
                        "output on 200-240 V, which it calls high line. In "
                        "countries whose sockets deliver 230 V, the 1,400 W "
                        "supply gives 1,400 W (drawing up to 8 A) and even the "
                        "2,400 W supply runs at full rating, at up to 13.5 A, "
                        "though its C19 inlet needs a matching cord and a "
                        "circuit rated for it. For such an office the wall "
                        "binds much later, and sound becomes the constraint "
                        "that decides the build."
                    ),
                    novice=(
                        "In countries where wall sockets deliver about 230 "
                        "volts, every power supply Dell offers for this server "
                        "gives its full labelled output. Dell calls this "
                        "higher voltage high line. Even the 2,400 watt supply "
                        "runs at full rating there, though it has a heavier "
                        "kind of plug and needs a cord and a circuit to match. "
                        "In an office like that, the wall stops being the "
                        "first limit. Noise becomes the thing that decides the "
                        "build."
                    ),
                    expert=(
                        "High line (200-240 V): every AC supply at full "
                        "rating. 1,400 W at up to 8 A; 2,400 W at up to 13.5 A "
                        "on a C19 cord and a circuit rated for it. The wall "
                        "binds late, so acoustics decide the build."
                    ),
                ),
            ),
            CatalogOption(
                id="dedicated-high-line",
                name="A dedicated 208-240 V circuit",
                summary=(
                    "What an electrician installs when the build outgrows "
                    "the office socket: the first step toward a server room."
                ),
                details=L(
                    standard=(
                        "A North American site that wants the larger supplies "
                        "at full output needs a 208 V or 240 V circuit run for "
                        "the server. That is a building change, and it is the "
                        "first of the data-hall requirements the trace counts. "
                        "Two such circuits from separate breakers, one per "
                        "supply, also remove the single point of failure the "
                        "cord-pull step points at. The Physics Rack Power app "
                        "in this repo models that kind of feed."
                    ),
                    novice=(
                        "A North American site that wants the larger power "
                        "supplies to give their full output has to have an "
                        "electrician install a higher-voltage circuit just for "
                        "the server. That is a change to the building. It is "
                        "the first of the data-centre requirements that the "
                        "trace counts. Two such circuits on separate breakers, "
                        "one for each power supply, also mean that no single "
                        "breaker or cord can take the server down. The Physics "
                        "Rack Power app in this project models that kind of "
                        "supply."
                    ),
                    expert=(
                        "A 208 V or 240 V circuit run for the server: a "
                        "building change, the first data-hall requirement the "
                        "trace counts. Two circuits on separate breakers, one "
                        "per supply, remove the single point of failure. See "
                        "Physics Rack Power."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supplies",
        name="Power supplies",
        blurb=L(
            standard=(
                "Two redundant, hot-swap units. The wattage on the label is "
                "what they give at 200-240 V."
            ),
            novice=(
                "The server has two power supplies. Either can be pulled out "
                "and replaced while the server runs, and each is a backup for "
                "the other. The watts printed on the label are what a supply "
                "gives on the higher voltage, 200 to 240 volts. On an ordinary "
                "120 volt socket some give less."
            ),
            expert=(
                "Two redundant, hot-swap units. Label wattage is the 200-240 V "
                "rating."
            ),
        ),
        limits="Two per server, matched wattage; 600 W to 2,800 W AC",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="psu-600-800",
                name="600 W or 800 W Platinum",
                summary=(
                    "Full output on any wall socket: 7.1 A or 9.2 A at most "
                    "from 100-120 V."
                ),
                details=L(
                    standard=(
                        "The two supplies that lose nothing at low line. Dell "
                        "lists the 600 W unit at up to 7.1 A and the 800 W "
                        "unit at up to 9.2 A from 100-120 V, both on ordinary "
                        "C13 cords. Dell's quietest acoustic test build uses "
                        "two 600 W units and its first Typical build two "
                        "800 W. Because the pair is redundant, the build's "
                        "load has to fit one of them."
                    ),
                    novice=(
                        "These are the two power supplies that give everything "
                        "on their label from an ordinary lower-voltage socket, "
                        "through an ordinary power cord. Dell's quietest test "
                        "build uses a pair of the 600 watt ones. The two "
                        "supplies are there so that one can fail without the "
                        "server stopping. That means the whole server has to "
                        "be able to run on one of them alone."
                    ),
                    expert=(
                        "No derating at low line: 600 W at up to 7.1 A, 800 W "
                        "at up to 9.2 A, on C13 cords. Near Desk build: 2 x "
                        "600 W; first Typical build: 2 x 800 W. Redundancy "
                        "means the load must fit one unit."
                    ),
                ),
            ),
            CatalogOption(
                id="psu-1100-1400",
                name="1,100 W Titanium or 1,400 W Platinum",
                summary=(
                    "Run from a 120 V socket, derated to 1,050 W and "
                    "drawing up to 12 A."
                ),
                details=L(
                    standard=(
                        "Dell's guide notes that a system with 1,400 W or "
                        "1,100 W supplies at 100-120 V has each derated to "
                        "1,050 W. Maximum input current is 12 A, exactly the "
                        "continuous limit of a 15 A circuit, so a server "
                        "working one of these hard needs the circuit to "
                        "itself. On 200-240 V they give their full rating."
                    ),
                    novice=(
                        "Plugged into an ordinary lower-voltage socket, each "
                        "of these supplies gives 1,050 watts, which is less "
                        "than its label says. Dell's guide states this. A "
                        "supply working that hard can draw 12 amps, and 12 "
                        "amps is all that a 15 amp office circuit should carry "
                        "for hours on end. So a server that leans on one of "
                        "these needs the circuit to itself. On the higher "
                        "voltage they give their full rating."
                    ),
                    expert=(
                        "At 100-120 V each is derated to 1,050 W (Dell). "
                        "Maximum input 12 A, the continuous limit of a 15 A "
                        "circuit, so the circuit must be dedicated. Full "
                        "rating at 200-240 V."
                    ),
                ),
            ),
            CatalogOption(
                id="psu-2400",
                name="2,400 W Platinum",
                summary=(
                    "The supply Dell's GPU test build uses: 1,400 W at "
                    "100-120 V, at up to 16 A through a C19 cord."
                ),
                details=L(
                    standard=(
                        "A wider (86 mm) unit with a C19 inlet. At low line it "
                        "is derated to 1,400 W and draws up to 16 A, which a "
                        "15 A office circuit cannot supply. On high line it "
                        "gives 2,400 W at up to 13.5 A. Two 300 W double-wide "
                        "GPUs with 225 W processors is the kind of build that "
                        "calls for it, and such a build needs a 200-240 V "
                        "circuit to get what the label says."
                    ),
                    novice=(
                        "A physically wider power supply with a heavier kind "
                        "of socket for its cord. On an ordinary lower-voltage "
                        "circuit it gives only 1,400 watts, and to do that it "
                        "draws up to 16 amps, more than a 15 amp office "
                        "circuit can supply. On the higher voltage it gives "
                        "its full 2,400 watts. A server with two large "
                        "graphics cards and the hottest processors is the kind "
                        "that needs it. Such a server needs a higher-voltage "
                        "circuit to get what the label promises."
                    ),
                    expert=(
                        "86 mm wide, C19 inlet. Low line: 1,400 W at up to 16 "
                        "A, beyond a 15 A circuit. High line: 2,400 W at up to "
                        "13.5 A. For 2 x 300 W double-wide GPUs with 225 W "
                        "processors, which therefore need 200-240 V."
                    ),
                ),
            ),
            CatalogOption(
                id="psu-hlac",
                name="700 W, 1,800 W or 2,800 W Titanium (HLAC)",
                summary=(
                    "High-line only: these do not run from a 100-120 V "
                    "socket at all."
                ),
                details=L(
                    standard=(
                        "HLAC is "
                        + term("HLAC", "Dell's label for high-line AC")
                        + ". The guide's table shows no 100-120 V rating for "
                          "these three, only 200-240 V. In a 230 V office the "
                          "700 W unit is an efficient choice for a small "
                          "build. In a 120 V office all three need a dedicated "
                          "circuit. Dell also lists DC-input and 277 V "
                          "supplies for telecom and industrial sites, which "
                          "this twin leaves out."
                    ),
                    novice=(
                        "These three power supplies work only on the higher "
                        "voltage, 200 to 240 volts. Dell's table gives no "
                        "rating at all for them on an ordinary 120 volt "
                        "socket. In an office wired at 230 volts the 700 watt "
                        "one is an efficient choice for a small build. In an "
                        "office wired at 120 volts, all three need a special "
                        "circuit installed. Dell also lists supplies for "
                        "telecom and industrial sites, which this twin leaves "
                        "out."
                    ),
                    expert=(
                        "HLAC: high-line AC only, no 100-120 V rating in "
                        "Dell's table. The 700 W unit suits a small build on "
                        "230 V; on 120 V all three need a dedicated circuit. "
                        "DC-input and 277 V supplies exist and are left out."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            standard=(
                "One or two Intel Xeon Scalable processors. Their wattage is "
                "also a choice about sound."
            ),
            novice=(
                "The server takes one or two Intel Xeon processors. A "
                "processor that uses more watts makes more heat, and the fans "
                "must work harder to remove it. So choosing a processor is "
                "also choosing how loud the server will be."
            ),
            expert=(
                "One or two Xeon Scalable processors. TDP is also an acoustic "
                "choice."
            ),
        ),
        limits="Up to two; 4th Gen up to 32 cores, 5th Gen up to 28; up to 250 W TDP each",
        region_ids=["cpu-1", "cpu-2"],
        options=[
            CatalogOption(
                id="xeon-125w",
                name="125 W class",
                summary=(
                    "What Dell's quietest test build uses: two 125 W "
                    "processors on standard heatsinks."
                ),
                details=L(
                    standard=(
                        "Thermal design power (TDP) is "
                        + term("TDP", "the heat a processor is designed to shed at sustained load")
                        + ", and so the heat the fans must move. Dell's Near "
                          "Desk acoustic configuration fits two 125 W parts. "
                          "The thermal matrix allows standard heatsinks up to "
                          "150 W and four standard fans up to 185 W."
                    ),
                    novice=(
                        "A processor turns the electricity it uses into heat. "
                        "Its thermal design power, or TDP, is the amount of "
                        "heat it is designed to give off when working "
                        "steadily, and so it is the heat the fans have to "
                        "carry away. Dell's quietest test build uses two "
                        "processors of 125 watts each, the lowest class in "
                        "this list. Processors of this class can use the "
                        "standard metal cooler and the smallest set of fans."
                    ),
                    expert=(
                        "TDP is the heat the fans must move. Near Desk "
                        "configuration: 2 x 125 W. Thermal matrix: standard "
                        "heatsinks up to 150 W, four standard fans up to 185 "
                        "W."
                    ),
                ),
            ),
            CatalogOption(
                id="xeon-185w",
                name="185 W class",
                summary=(
                    "The processors in Dell's two Typical test builds, "
                    "which measure 4.7 to 5.3 bels operating."
                ),
                details=L(
                    standard=(
                        "Above 150 W the thermal matrix calls for the "
                        "high-performance heatsink. Dell's Typical "
                        "configurations pair two 185 W processors with sixteen "
                        "memory modules, 25 GbE cards and twelve to sixteen "
                        "drives. The guide's acoustics table has five columns "
                        "and its configuration table four, under different "
                        "names, so which column is which Typical build is not "
                        "stated; the middle columns run from 4.7 to 5.3 bels "
                        "operating."
                    ),
                    novice=(
                        "A middle class of processor. Above 150 watts Dell "
                        "requires a larger, better cooler on the processor. "
                        "Dell's two Typical test builds use two of these "
                        "processors with all sixteen memory slots filled, "
                        "faster network cards and twelve to sixteen drives. "
                        "Dell's guide lists its noise measurements in five "
                        "columns and its test builds in four, under different "
                        "names. It does not say which column belongs to which "
                        "build. The middle columns are somewhat louder than "
                        "the quietest one."
                    ),
                    expert=(
                        "Above 150 W the matrix calls for the high-performance "
                        "heatsink. Typical configurations: 2 x 185 W, 16 "
                        "DIMMs, 25 GbE, 12 to 16 drives. The acoustics table "
                        "(five columns) is not mapped to the configuration "
                        "table (four); the middle columns run 4.7 to 5.3 bels "
                        "operating."
                    ),
                ),
            ),
            CatalogOption(
                id="xeon-225-250w",
                name="225 W to 250 W class",
                summary=(
                    "The top of the range, used in Dell's GPU test build; "
                    "needs eight fans or the high-performance kind."
                ),
                details=L(
                    standard=(
                        "The thermal matrix supports processors above 185 W "
                        "only with eight standard fans or with "
                        "high-performance fans. Dell's GPU acoustic "
                        "configuration uses two 225 W processors. The guide "
                        "names processor TDP among the strong drivers of "
                        "acoustic output."
                    ),
                    novice=(
                        "The most powerful processors the server takes. Dell "
                        "supports them only with a full set of eight fans or "
                        "with the stronger kind of fan. Dell's test build with "
                        "graphics cards uses two processors of 225 watts. The "
                        "guide names processor heat as one of the main things "
                        "that make the server louder."
                    ),
                    expert=(
                        "Above 185 W: eight standard fans or HPR fans (thermal "
                        "matrix). GPU acoustic configuration: 2 x 225 W. TDP "
                        "is named a strong acoustic driver."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Sixteen DDR5 slots, eight per processor.",
        limits="16 RDIMM slots; 4,800 MT/s (4th Gen) or 5,600 MT/s modules (5th Gen)",
        region_ids=_DIMMS,
        options=[
            CatalogOption(
                id="rdimm-up-to-64",
                name="RDIMMs of 64 GB or less",
                summary="Supported with either fan grade.",
                details=L(
                    standard=(
                        "RDIMM means registered DIMM: "
                        + term("RDIMM", "a memory module with a buffer chip for the address and control signals")
                        + ", the normal kind in servers, here with error "
                          "correction (ECC). Modules up to 64 GB run with "
                          "standard or high-performance fans. Dell's Near Desk "
                          "build fits eight 16 GB modules, one bank per "
                          "processor; filling all sixteen slots gives every "
                          "memory channel a module."
                    ),
                    novice=(
                        "Servers use a kind of memory module called a "
                        "registered DIMM, or RDIMM. It has an extra chip that "
                        "steadies the signals, and it can detect and correct "
                        "errors in what it stores. Modules of 64 GB or smaller "
                        "work with either kind of fan. Dell's quietest build "
                        "has eight modules of 16 GB, half of the slots. "
                        "Filling all sixteen slots puts a module on every one "
                        "of the processors' memory channels."
                    ),
                    expert=(
                        "Registered ECC DIMMs. Up to 64 GB per module on STD "
                        "or HPR fans. Near Desk: 8 x 16 GB, one bank per "
                        "processor; sixteen fills every channel."
                    ),
                ),
            ),
            CatalogOption(
                id="rdimm-96-128",
                name="RDIMMs of 96 GB or 128 GB",
                summary="Supported only with high-performance fans.",
                details=L(
                    standard=(
                        "The guide's thermal notes say memory of 96 GB to "
                        "128 GB per module is supported by high-performance "
                        "fans only. Dense modules run hotter, and the answer "
                        "is more air. A large-memory build is therefore also "
                        "a louder-fan build, something to know before putting "
                        "one beside a desk."
                    ),
                    novice=(
                        "The largest memory modules pack more into the same "
                        "space and run hotter. Dell's guide says they are "
                        "supported only with the stronger fans, which move "
                        "more air. A server with a great deal of memory is "
                        "therefore also a server with louder fans. That is "
                        "worth knowing before putting one beside a desk."
                    ),
                    expert=(
                        "96 GB to 128 GB modules: HPR fans only (thermal "
                        "notes). A large-memory build is a louder build."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fans",
        name="Fans",
        blurb=L(
            standard=(
                "Up to eight hot-swap fans in two grades. The thermal matrix "
                "picks the set; the set picks the sound."
            ),
            novice=(
                "The server holds up to eight fans, which can be replaced "
                "while it runs, and they come in a standard and a stronger "
                "kind. Dell publishes a table that says which fans a given set "
                "of parts needs. The fans you end up with decide how loud the "
                "server is."
            ),
            expert=(
                "Up to eight hot-swap fans, STD or HPR. The thermal matrix "
                "picks the set; the set picks the sound."
            ),
        ),
        limits="Up to eight; Standard (STD) or High Performance (HPR); N+1 redundancy with the full set",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="std-4",
                name="Four standard fans",
                summary=(
                    "The minimum for processors up to 185 W, with no fan "
                    "redundancy."
                ),
                details=(
                    "Dell's thermal matrix allows four standard fans for "
                    "one or two processors up to 185 W with no GPUs. If "
                    "one fails there is no spare, so the server has to be "
                    "serviced promptly. The single-processor 8 x 3.5-inch "
                    "build can run on three."
                ),
            ),
            CatalogOption(
                id="std-8",
                name="Eight standard fans",
                summary=(
                    "Processors up to 250 W, and the server keeps running "
                    "with one fan failed."
                ),
                details=L(
                    standard=(
                        "The full standard set supports the whole processor "
                        "range and gives what Dell calls N+1 redundancy: "
                        "continuous operation with one fan failed. The trace "
                        "assumes this set. Dell does not state which fan set "
                        "its acoustic test builds used."
                    ),
                    novice=(
                        "The full set of eight standard fans cools any "
                        "processor the server takes. It also means the server "
                        "keeps running if one fan fails, because the other "
                        "seven are enough. The trace assumes this set. Dell "
                        "does not say which fans were fitted in the builds "
                        "whose noise it measured."
                    ),
                    expert=(
                        "Full STD set: whole processor range, N+1 (continuous "
                        "operation with one fan failed). The trace's "
                        "assumption; Dell does not state the fan set of its "
                        "acoustic builds."
                    ),
                ),
            ),
            CatalogOption(
                id="hpr",
                name="High-performance fans",
                summary=(
                    "Required for GPUs above 75 W, NVMe-heavy builds and "
                    "the densest memory."
                ),
                details=L(
                    standard=(
                        "The matrix lists HPR sets of four, seven (with a "
                        "tape drive) or eight. GPUs above 75 W need the "
                        "eight-fan HPR set; the 8 x 3.5-inch plus 8 x NVMe "
                        "chassis needs HPR fans in any count. They move more "
                        "air and make more sound doing it."
                    ),
                    novice=(
                        "A stronger kind of fan that moves more air and makes "
                        "more noise doing it. Dell's table requires these fans "
                        "for graphics cards above 75 watts, where it calls for "
                        "all eight. It also requires them for the build that "
                        "mixes large drives with fast NVMe drives."
                    ),
                    expert=(
                        "HPR sets of four, seven (with a tape drive) or eight. "
                        "GPUs above 75 W need eight HPR; the 8 x 3.5-inch plus "
                        "8 x NVMe chassis needs HPR in any count."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives and bays",
        blurb="The front of the tower: large bays, small bays, or both.",
        limits="Up to 12 x 3.5-inch, 24 x 2.5-inch, or 8 x 3.5-inch + 8 x 2.5-inch NVMe",
        region_ids=["drive-bay"],
        options=[
            CatalogOption(
                id="sff-sas-sata",
                name="2.5-inch SAS or SATA",
                summary="8, 16 or 24 small bays; the trace's build is 16 bays with four drives.",
                details=L(
                    standard=(
                        "The small-form-factor chassis in three sizes. Dell's "
                        "Near Desk test build is the 16-bay version with four "
                        "10,000 rpm SAS drives. Spinning drives make their own "
                        "sound as well as heat; Dell's operating test mode "
                        "counts active drives for that reason."
                    ),
                    novice=(
                        "A front with small drive bays, sold with 8, 16 or 24 "
                        "of them. Dell's quietest test build is the 16-bay "
                        "version with four spinning drives fitted. Spinning "
                        "drives make noise of their own as well as heat. That "
                        "is why Dell's noise test under load counts drives "
                        "that are active."
                    ),
                    expert=(
                        "SFF chassis, 8, 16 or 24 bays. Near Desk: 16-bay with "
                        "4 x 10,000 rpm SAS. Dell's operating test mode counts "
                        "active drives."
                    ),
                ),
            ),
            CatalogOption(
                id="lff-sas-sata",
                name="3.5-inch SAS or SATA",
                summary="8 or 12 large bays for capacity; up to 48 kg fully loaded.",
                details=(
                    "The capacity build: large drives for file shares, "
                    "backups and video. A full 12-bay tower weighs up to "
                    "48 kg, which decides whether it goes under a desk or "
                    "stays where it was first put down."
                ),
            ),
            CatalogOption(
                id="lff-plus-nvme",
                name="8 x 3.5-inch plus 8 x 2.5-inch NVMe",
                summary="Capacity and fast flash in one tower, on high-performance fans.",
                details=L(
                    standard=(
                        "NVMe drives attach over PCIe and are much faster than "
                        "SAS or SATA. The guide notes they also draw more "
                        "power and pre-heat the processors and memory behind "
                        "them, and the thermal matrix requires "
                        "high-performance fans for this chassis."
                    ),
                    novice=(
                        "NVMe drives are flash drives that connect by PCIe, "
                        "the same fast connection that expansion cards use, "
                        "and they are much faster than the older SAS and SATA "
                        "kinds. The guide notes that they also use more power. "
                        "Air enters the server through the drives, so they "
                        "warm the air before it reaches the processors and "
                        "memory behind them. Dell's table requires the "
                        "stronger fans for this build."
                    ),
                    expert=(
                        "NVMe over PCIe: faster, more power, and pre-heats the "
                        "processors and memory downstream. The thermal matrix "
                        "requires HPR fans for this chassis."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-controller",
        name="Storage controller",
        blurb=L(
            standard=(
                "A front-mounted PERC, so no card slot is spent on storage."
            ),
            novice=(
                "A storage controller is the part that runs the drives and "
                "groups them so that one can fail without losing data. Dell's "
                "is called a PERC. In this server it mounts at the front, "
                "behind the drives, so it does not use up one of the six card "
                "slots."
            ),
            expert=(
                "A front-mounted PERC: no PCIe slot spent on storage."
            ),
        ),
        limits="One front PERC (PERC 11 or PERC 12 families); software RAID for NVMe",
        region_ids=["front-perc"],
        options=[
            CatalogOption(
                id="fperc-h345",
                name="Front PERC H345",
                summary="The entry controller in Dell's quietest test build.",
                details=(
                    "PERC is the PowerEdge RAID Controller. The front "
                    "version mounts behind the backplane. The H345 is the "
                    "entry model, enough to mirror or stripe a handful of "
                    "drives for a small office's files."
                ),
            ),
            CatalogOption(
                id="fperc-h755",
                name="Front PERC H755",
                summary="The cached controller used in Dell's larger test builds.",
                details=L(
                    standard=(
                        "A controller with its own cache memory for write "
                        "performance on larger RAID sets. The PERC 13 twin in "
                        "this repo follows what a cached controller does with "
                        "an acknowledged write when the power is cut, which "
                        "in an office is a livelier question than in a data "
                        "hall."
                    ),
                    novice=(
                        "A controller with memory of its own, called a cache, "
                        "which lets it accept writes faster when it runs a "
                        "large group of drives. The PERC 13 twin in this "
                        "project follows what such a controller does with data "
                        "it has already said was saved when the power is cut. "
                        "In an office that is a livelier question than in a "
                        "data centre."
                    ),
                    expert=(
                        "Cached, for write performance on larger RAID sets. "
                        "The PERC 13 twin follows an acknowledged write "
                        "through a power cut."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Card slots",
        blurb=L(
            standard=(
                "Six PCIe slots. What goes in them moves the server along "
                "Dell's acoustics table more than anything else."
            ),
            novice=(
                "The server has six slots for expansion cards. What you put in "
                "them changes how loud the server is more than any other "
                "choice."
            ),
            expert=(
                "Six PCIe slots. Their contents move the build along the "
                "acoustics table more than anything else."
            ),
        ),
        limits="Six slots (2 Gen5, 4 Gen4); up to 2 x 300 W double-wide or 6 x 75 W single-wide GPUs",
        region_ids=["slots"],
        options=[
            CatalogOption(
                id="slots-empty",
                name="Empty",
                summary="As in the trace: nothing fitted, nothing to cool.",
                details=(
                    "Dell's Near Desk configuration leaves all six slots "
                    "empty. That is a large part of why it is the quietest "
                    "column of the table."
                ),
            ),
            CatalogOption(
                id="nic-25g",
                name="25 GbE network cards",
                summary="Named by Dell as raising sound at idle and under load.",
                details=(
                    "The guide's list of acoustical dependencies says that "
                    "when a 25 Gb network card is installed, output is "
                    "higher in both idle and operating conditions. Dell's "
                    "Typical builds carry two."
                ),
            ),
            CatalogOption(
                id="gpu-single-wide",
                name="Single-wide GPUs up to 75 W",
                summary="Up to six small accelerators for inference.",
                details=(
                    "Cards that take their power from the slot. "
                    "StorageReview tested a T560 with five NVIDIA L4 "
                    "cards. The guide puts GPUs of 75 W and above in the "
                    "same list as 25 GbE cards: higher sound at idle and "
                    "under load."
                ),
            ),
            CatalogOption(
                id="gpu-double-wide",
                name="Double-wide GPUs up to 300 W",
                summary="Up to two, on GPU risers, high-performance fans and large supplies.",
                details=L(
                    standard=(
                        "Dell's GPU acoustic configuration: two double-wide "
                        "GPUs, two 225 W processors and two 2,400 W supplies. "
                        "The loudest column of the acoustics table reaches 8.6 "
                        "bels and 72 dB(A) operating, a sound power about "
                        "sixteen thousand times that of the quietest column. "
                        "The guide does not map its columns to its "
                        "configurations; the twin reads the loudest as this "
                        "build."
                    ),
                    novice=(
                        "A large graphics card takes the width of two slots "
                        "and up to 300 watts. Dell's test build with graphics "
                        "cards has two of them, two 225 watt processors and "
                        "two 2,400 watt power supplies. The loudest column of "
                        "Dell's noise table reaches 8.6 bels. The bel scale "
                        "multiplies, so that is about sixteen thousand times "
                        "the sound power of the quietest column. The guide "
                        "does not say which of its builds each column belongs "
                        "to. This twin takes the loudest column to be this "
                        "build."
                    ),
                    expert=(
                        "GPU acoustic configuration: 2 double-wide GPUs, 2 x "
                        "225 W processors, 2 x 2,400 W supplies. Loudest "
                        "column: 8.6 bels, 72 dB(A) operating, about 16,000 "
                        "times the quietest column's sound power. "
                        "Column-to-configuration mapping is this twin's "
                        "reading."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb="Two ports on the board, and one standard card slot for more.",
        limits="2 x 1 GbE LOM; one OCP 3.0 slot",
        region_ids=["lom-ocp"],
        options=[
            CatalogOption(
                id="lom-1g",
                name="Onboard 2 x 1 GbE",
                summary="Enough for a small office's file and application traffic.",
                details=(
                    "LOM is LAN on motherboard: two gigabit ports built "
                    "in, needing no card and adding no heat to speak of."
                ),
            ),
            CatalogOption(
                id="ocp-10g",
                name="OCP 3.0 card, 10 GbE",
                summary="The card in Dell's quietest test build.",
                details=L(
                    standard=(
                        "OCP 3.0 is "
                        + term("OCP 3.0", "the Open Compute Project's standard small network card")
                        + ", fitted in its own slot at the rear. Dell's Near "
                          "Desk configuration uses a two-port 10 GbE card; the "
                          "louder builds use 10/25 GbE."
                    ),
                    novice=(
                        "OCP 3.0 is a standard shape for a small network card, "
                        "set by the Open Compute Project. The card goes in a "
                        "slot of its own at the back of the server and uses "
                        "none of the six main slots. Dell's quietest build has "
                        "one with two ports that each carry 10 gigabits a "
                        "second. The louder builds use faster cards."
                    ),
                    expert=(
                        "OCP 3.0 card in its own rear slot. Near Desk: "
                        "two-port 10 GbE; the louder builds use 10/25 GbE."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and thermal settings",
        blurb=L(
            standard=(
                "iDRAC9 lets someone elsewhere run the server, and holds the "
                "settings that trade sound for performance."
            ),
            novice=(
                "The server has a small built-in management computer called "
                "iDRAC9. It lets someone in another place run the server. It "
                "also keeps the settings that decide whether the server "
                "favours quiet or speed."
            ),
            expert=(
                "iDRAC9: remote operation, and the settings that trade sound "
                "for performance."
            ),
        ),
        limits="iDRAC9 with a dedicated port; thermal profiles set in BIOS or iDRAC",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac9-remote",
                name="iDRAC9 remote management",
                summary="Console, power control and alerts over its own network port.",
                details=L(
                    standard=(
                        "The integrated Dell Remote Access Controller runs on "
                        "standby power whenever a cord is in. A site with no "
                        "server room usually has no server administrator "
                        "either, so remote management does the work a person "
                        "in the data hall would. The NativeEdge twin in this "
                        "repo shows the same idea across hundreds of sites."
                    ),
                    novice=(
                        "The iDRAC is a small computer inside the server that "
                        "is awake whenever the power cord is plugged in, even "
                        "when the server itself is switched off. Through its "
                        "own network socket someone far away can see the "
                        "server's screen, turn it on and off and receive "
                        "warnings. A site with no server room usually has no "
                        "server administrator either. Remote management does "
                        "the work that a person standing in the data centre "
                        "would do. The NativeEdge twin in this project shows "
                        "the same idea across hundreds of sites."
                    ),
                    expert=(
                        "Runs on standby power whenever a cord is in. Stands "
                        "in for the administrator a site without a server room "
                        "does not have. The NativeEdge twin shows the idea at "
                        "hundreds of sites."
                    ),
                ),
            ),
            CatalogOption(
                id="thermal-default",
                name="Default thermal profile",
                summary="The setting Dell's acoustic figures assume; generally the quietest.",
                details=(
                    "The guide says the default profile generally gives "
                    "lower fan speed and lower acoustic output than the "
                    "others, and that Maximum Performance gives higher "
                    "output. Dell's category tests require default "
                    "thermal settings."
                ),
            ),
            CatalogOption(
                id="sound-cap",
                name="Sound cap",
                summary="Limits acoustic output by giving up some processor performance.",
                details=L(
                    standard=(
                        "Described in the guide for products that support the "
                        "feature: a cap on maximum acoustic output, paid for "
                        "in processor performance. It is the software form of "
                        "this twin's argument, that in an office sound is a "
                        "budget like watts."
                    ),
                    novice=(
                        "A setting that puts a ceiling on how much noise the "
                        "server may make. To stay under it the server holds "
                        "its processors back, so it does a little less work. "
                        "The guide describes it for products that support the "
                        "feature. It is the software version of the point this "
                        "twin makes: in an office, noise is a budget to be "
                        "kept, in the way watts are."
                    ),
                    expert=(
                        "A ceiling on acoustic output, paid for in processor "
                        "performance, on products that support it. Sound as a "
                        "budget, like watts."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Boot storage",
        blurb="The operating system on its own mirrored pair.",
        limits="One BOSS-N1: 2 x M.2 NVMe, hardware RAID 1",
        region_ids=["boss"],
        options=[
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1",
                summary="Two M.2 drives in a hardware mirror, apart from the data bays.",
                details=L(
                    standard=(
                        "The Boot Optimized Storage Subsystem keeps the "
                        "operating system on two small NVMe drives that mirror "
                        "each other, so one can fail without stopping the "
                        "server and every front bay stays free for data."
                    ),
                    novice=(
                        "Dell's name for this is the Boot Optimized Storage "
                        "Subsystem. It keeps the operating system on two small "
                        "drives that hold identical copies. If one fails, the "
                        "server carries on with the other. Because the "
                        "operating system has its own drives, every bay at the "
                        "front stays free for data."
                    ),
                    expert=(
                        "2 x M.2 NVMe in hardware RAID 1 for the OS. Survives "
                        "one drive failing and leaves every front bay for "
                        "data."
                    ),
                ),
            ),
        ],
    ),
]
