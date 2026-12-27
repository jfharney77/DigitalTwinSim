"""Sled-anatomy data: a PowerEdge XR8720t in its network-optimized build.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a top-down look into one half-width 2U sled, front at the left,
on the 100 x 46 canvas the R760 and R770 twins use. Everything a technician
plugs a cable into is on the front face: a strip of timing connectors, two
OCP network cards of eight SFP28 ports each, the eight embedded SFP28 ports
between them, and the management ports. Behind the face is the one processor,
drawn as the cores and, inside the same package outline, the vRAN Boost
accelerator. Memory flanks it. Fans and the DC feed from the chassis are at
the rear.

The geometry lessons, all pinned by tests: every port and the timing
connectors are on the front face of the one sled; the accelerator is inside
the processor package and smaller than the cores; there is no card slot
anywhere for a separate accelerator; and the sled has no power supply of its
own.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, SledAnatomy, SledRegion, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
SLED_ILLO = Photo(
    url="/xr8720t-cell-site.svg",
    caption=(
        "A cell site, schematically: radios on the mast, and one sled below "
        "holding the ports, the clock, the cores and the accelerator."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

_FAN_DESC = L(
    standard=(
        "One of four fan modules at the rear of the sled. Dell's page lists two "
        "sets of cabled fans, four modules in all; a reseller's copy of Dell's "
        "technical guide adds that they are not hot-swappable and that the "
        "airflow is reversed, so cables at the front sit on the exhaust side. "
        "The sled is rated to run from -5 to 55 degrees C. In this twin the fans "
        "start with main power and rise as the processor takes load; the duty "
        "figures are illustrative."
    ),
    novice=(
        "One of four fan modules at the back of the sled. Dell's page "
        "lists two sets of cabled fans, four modules in all. A "
        "reseller's copy of Dell's technical guide adds two details. "
        "The fans are not hot-swappable, so one cannot be replaced "
        "while the sled is running. And the airflow is reversed, which "
        "means the cables at the front sit where the warm air comes "
        "out. The sled is rated to run from -5 to 55 degrees C. In "
        "this twin the fans start when main power comes on and speed "
        "up as the processor takes on work. The fan speed figures are "
        "illustrative."
    ),
    expert=(
        "One of four rear fan modules, two cabled sets (Dell's page). "
        "Not hot-swappable; airflow reversed, so front cabling is on "
        "the exhaust side (reseller's copy of Dell's technical guide). "
        "Rated -5 to 55 degrees C. Fans start with main power and rise "
        "with load; duty figures illustrative."
    ),
)

_DIMM_DESC = L(
    standard=(
        "One of two banks of four DDR5 slots, eight in all with the larger (XCC) "
        "processor and four with the smaller (HCC) one. Dell lists registered "
        "DDR5 at up to 6,400 MT/s (megatransfers per second), one module per "
        "memory channel, and a maximum of 768 GB with eight slots. A distributed "
        "unit does not need much memory by server standards; what it needs is "
        "for every channel to be populated so the processor's memory bandwidth "
        "is not halved. Each module is trained at power-on, which is most of the "
        "wait before the operating system starts."
    ),
    novice=(
        "One of two banks of four memory slots. With the larger (XCC) "
        "processor the sled has eight slots, and with the smaller "
        "(HCC) one it has four. Dell lists DDR5 memory of the "
        "registered kind, at up to 6,400 MT/s (megatransfers per "
        "second, a measure of speed), with one module on each memory "
        "channel and at most 768 GB when all eight slots are filled. A "
        "distributed unit does not need much memory by server "
        "standards. What it needs is a module on every channel, "
        "because leaving channels empty would halve the rate at which "
        "the processor can move data in and out of memory. At power-on "
        "the sled tests and tunes each module, which is called "
        "training. Training takes up most of the wait before the "
        "operating system starts."
    ),
    expert=(
        "One of two four-slot DDR5 banks: eight slots with XCC, four "
        "with HCC. RDIMMs at up to 6,400 MT/s, one per channel, 768 GB "
        "maximum with eight (Dell). A DU needs every channel populated "
        "for memory bandwidth, not capacity. Training at power-on is "
        "most of the wait before the OS."
    ),
)

_OCP_DESC = L(
    standard=(
        "One of two optional network cards in the network-optimized build. Each "
        "is a DSFF OCP NIC 3.0 card (an Open Compute Project card in the taller "
        "double-stack form factor) with eight SFP28 cages running at 10 or 25 "
        "gigabits per second. Dell's release names the adapter family: the Intel "
        "Ethernet E830-XXVDA8F, with what Dell calls a hardware-enhanced timing "
        "follower and support for PTP, PTM and SyncE. That matters because of "
        "what plugs in here. These ports are mostly fronthaul: the links out to "
        "the radios on the mast, which must be time-stamped in hardware, at the "
        "port, to keep every radio in step. Two cards and the embedded ports "
        "make 24 SFP28 ports on one sled, 600 Gb/s in total at 25 Gb/s each."
    ),
    novice=(
        "One of two optional network cards in the network-optimized "
        "build. It follows OCP NIC 3.0, the Open Compute Project's "
        "standard for network cards, in the taller double-stack size "
        "called DSFF. It has eight SFP28 sockets, each of which takes "
        "a link running at 10 or 25 gigabits a second. Dell's release "
        "names the adapter family: the Intel Ethernet E830-XXVDA8F. "
        "Dell says it has a hardware-enhanced timing follower and "
        "supports PTP, PTM and SyncE, three methods of carrying "
        "accurate time. That matters because of what plugs in here. "
        "Most of these ports are fronthaul, the links out to the "
        "radios on the mast. Data on those links has to be stamped "
        "with the time by hardware, at the port, to keep every radio "
        "in step. With two of these cards and the ports built into the "
        "sled there are 24 SFP28 ports on one sled. At 25 gigabits a "
        "second each, that is 600 gigabits a second in total."
    ),
    expert=(
        "Optional DSFF OCP NIC 3.0 card, one of two, 8 x SFP28 at "
        "10/25 Gb/s: Intel Ethernet E830-XXVDA8F with a "
        "hardware-enhanced timing follower, PTP, PTM and SyncE (Dell's "
        "release). Mostly fronthaul, which needs hardware timestamps "
        "at the port. Two cards plus the embedded ports give 24 SFP28, "
        "600 Gb/s at 25 Gb/s each."
    ),
)

ANATOMY = SledAnatomy(
    id="xr8720t",
    name="PowerEdge XR8720t · a Cloud RAN distributed unit in one sled",
    vendor="Dell Technologies",
    form_factor="Half-width 2U compute sled for the XR8000r chassis, front I/O, about 430 mm deep",
    generation="Intel Xeon 6 SoC with vRAN Boost; announced September 30, 2025",
    year=2025,
    width=100,
    height=46,
    overview=L(
        novice=(
            "A mobile phone mast has radios at the top and, at the bottom or "
            "in a nearby cabinet, a computer that does the heavy arithmetic "
            "of turning data into radio signals and back. That computer is "
            "called a distributed unit. For years it was a purpose-built "
            "box from the radio maker. Cloud RAN is the practice of using "
            "an ordinary server and software in its place. The catch has "
            "been that one ordinary server was often not enough: operators "
            "needed more than one, or a server with an extra accelerator "
            "card for the hardest sums, and enough network ports to reach "
            "every radio. This is Dell's answer, announced in September "
            "2025. It is a sled, a server about half the width of a rack, "
            "with one large processor that has the accelerator built into "
            "it, 24 network ports on its front for the radios, and "
            "connectors for the very precise clock signals a mast needs. "
            "Dell calls it the first single-server solution for Cloud RAN; "
            "that is Dell's own claim. This simulation shows a cell site "
            "being switched on with one of these sleds, and it shows a rule "
            "that every mast follows: no radio transmits until the "
            "computer's clock agrees with the network's."
        ),
        plain=(
            "The XR8720t is a half-width 2U server sled for Dell's rugged "
            "XR8000r chassis, built to be a Cloud RAN distributed unit "
            "(DU): the computer at a cell site that runs the radio "
            "network's real-time signal processing as software. It has one "
            "Intel Xeon 6 SoC with up to 72 cores and with Intel's vRAN "
            "Boost accelerator inside the processor, so there is no "
            "separate accelerator card. Its front face carries up to 24 "
            "SFP28 ports at 25 Gb/s for the links to the radios, and "
            "connectors for timing signals. Dell says this makes it the "
            "first single-server solution for Cloud RAN, where earlier "
            "builds often needed several servers. The trace brings a cell "
            "site up on one sled: power, boot, timing lock, radio links, "
            "the signal-processing software, and then the sectors go on "
            "air, never before the clock is locked. Sector counts and the "
            "site's port and core needs are illustrative; Dell publishes "
            "none."
        ),
        standard=(
            "The PowerEdge XR8720t is a half-width 2U compute sled for the "
            "XR8000r chassis, announced on September 30, 2025, with Dell "
            "stating global availability in the first quarter of 2026. Dell "
            "calls it the industry's first single-server solution for Open "
            "RAN and Cloud RAN, a claim its release footnotes to Dell's own "
            "internal analysis. The idea this twin is built around is that "
            "a whole Cloud RAN distributed unit (DU) fits in one sled. "
            "Three things are in the same box. The processor is one Intel "
            "Xeon 6 SoC with up to 72 cores. The layer-1 accelerator, "
            "Intel vRAN Boost, is inside that processor, not on a PCIe "
            "card; Intel first integrated it a generation earlier, so that "
            "part is inherited, not new. And the front face carries up to "
            "24 SFP28 ports for fronthaul (the links to the radios) on "
            "Intel E830 adapters with hardware timing support for PTP "
            "(Precision Time Protocol) and SyncE (Synchronous Ethernet), "
            "with SMA timing connectors beside them. Dell's blog says the "
            "sled has double the ports and more than double the cores of "
            "its predecessor, and that demanding sites need 16 to 24 "
            "ports. The trace is a cell site coming up on one sled, and it "
            "pins a second rule: the clock locks strictly before the first "
            "sector transmits. The drawing says the first idea in space: "
            "every port and the timing connectors are on one front face, "
            "the accelerator is inside the processor outline, and there is "
            "no slot where an accelerator card would go. The sector count, "
            "the site's demand and every wattage and timing are "
            "illustrative; the bring-up order is this twin's reading of "
            "common practice, not a published Dell sequence."
        ),
        technical=(
            "Half-width 2U sled, XR8000r chassis (two sleds, two shared "
            "1,400 W -48 VDC PSUs), 431 mm deep, -5 to 55 C, NEBS Level 3. "
            "One Xeon 6 SoC: HCC up to 40 cores with 4 DDR5 slots, XCC up "
            "to 72 with 8; integrated vRAN Boost. Network-optimized build: "
            "8 embedded SFP28 plus two DSFF OCP NIC 3.0 cards of 8 SFP28 "
            "(Intel E830-XXVDA8F, PTP/PTM/SyncE, hardware timing "
            "follower): 24 ports, 600 Gb/s. SMA ePPS in/out, optional GNSS. "
            "Up to three M.2 NVMe. Asserted: serversPerSite = max over "
            "ports and cores of ceil(need / sled) = 1 for the illustrative "
            "site and 2 for a sled with half the ports; acceleratorCards "
            "counted from the fitted cards = 0; timingLocked strictly "
            "before sectorsOnAir > 0; unsyncedSectors 0 throughout; timing "
            "lock holds max dwell. Sector count, site demand, watts, "
            "timings illustrative. A reseller's copy of Dell's guide lists "
            "the 64- and 72-core parts as not available at initial launch."
        ),
        expert=(
            "Half-width 2U XR8000r sled: one Xeon 6 SoC (to 72c) with vRAN "
            "Boost, 24x SFP28 on E830 with PTP/SyncE, SMA ePPS/GNSS. One "
            "sled per DU; no accelerator card; no carrier before lock."
        ),
    ),
    regions=[
        SledRegion(
            id="timing", kind="timing", label="Timing · SMA",
            x=0, y=0, w=12, h=6,
            description=L(
                standard=(
                    "The sled's timing hardware, drawn where it reaches the "
                    "front face. The clock that gets steered lives in the "
                    "network hardware; these connectors are how it is checked "
                    "or fed from outside. Dell's page lists "
                    "two SMA connectors ("
                    + term("SMA connector", "small threaded coaxial sockets")
                    + ") for "
                    "ePPS input and output, a one-pulse-per-second reference "
                    "that lets the sled take its time from, or give it to, "
                    "other equipment, and one optional SMA connector for a "
                    "GNSS antenna (GNSS is the family of satellite systems that "
                    "includes GPS). A reseller's copy of Dell's technical guide "
                    "adds an optional u-blox GNSS receiver and an optional "
                    "Microchip timing module with a holdover oscillator, and "
                    "says the module was not offered at initial launch. A cell "
                    "site needs time to well under a microsecond because "
                    "neighbouring masts share radio spectrum by taking turns, "
                    "and a mast whose clock is off transmits into its "
                    "neighbour's turn to listen. In this twin's trace the sled "
                    "takes its time from the network over PTP and SyncE, which "
                    "is the role Dell names (a timing follower); the GNSS path "
                    "is the alternative."
                ),
                novice=(
                    "A cell site has to know the time very exactly, to well under "
                    "a millionth of a second. Neighbouring masts share radio "
                    "spectrum by taking turns, and a mast whose clock is off "
                    "transmits while its neighbour is trying to listen. This "
                    "region is the sled's timing hardware, drawn where it reaches "
                    "the front. The clock that is kept in step lives in the "
                    "network hardware. The connectors here are how it is checked, "
                    "or fed, from outside. Dell's page lists two SMA connectors, "
                    "small threaded sockets for coaxial cable, that carry a "
                    "reference pulse once a second (ePPS), one in and one out, so "
                    "the sled can take its time from other equipment or give it. A "
                    "third SMA connector, optional, is for a GNSS antenna. GNSS is "
                    "the family of satellite systems that includes GPS. A "
                    "reseller's copy of Dell's technical guide adds an optional "
                    "u-blox GNSS receiver and an optional Microchip timing module "
                    "with a holdover oscillator, and says the module was not "
                    "offered at initial launch. In this twin's trace the sled "
                    "takes its time from the network, using two methods called PTP "
                    "and SyncE. Dell's name for that role is a timing follower. "
                    "The satellite route is the alternative."
                ),
                expert=(
                    "Timing I/O at the front face; the steered clock is in the "
                    "network hardware. Two SMA for ePPS in and out, one optional "
                    "SMA for GNSS (Dell's page). Optional u-blox GNSS receiver and "
                    "Microchip holdover timing module, the module not offered at "
                    "initial launch (reseller's copy of Dell's technical guide). "
                    "Sub-microsecond time is needed because neighbouring masts "
                    "share spectrum by taking turns. The trace runs the sled as a "
                    "PTP and SyncE timing follower; GNSS is the alternative."
                ),
            ),
        ),
        SledRegion(
            id="ocp-1", kind="nic", label="OCP · 8x SFP28",
            x=0, y=7, w=12, h=10, description=_OCP_DESC,
        ),
        SledRegion(
            id="ports-embedded", kind="ports", label="8x SFP28",
            x=0, y=18, w=12, h=10,
            description=L(
                standard=(
                    "The eight embedded SFP28 ports of the network-optimized "
                    "build, at 10 or 25 Gb/s each. They are part of the sled, "
                    "not a card. In this twin's illustrative site two of them "
                    "carry the transport links back toward the operator's "
                    "network (midhaul to the centralized unit, and backhaul), "
                    "and those are the links the timing arrives on. Dell's "
                    "page does not say whether these ports are driven by the "
                    "Ethernet built into the Xeon 6 SoC or by a separate "
                    "controller, so the twin does not say either. The other "
                    "build Dell sells, called flexible, swaps these for two "
                    "100 GbE QSFP ports and three PCIe slots; the two builds "
                    "cannot be combined."
                ),
                novice=(
                    "Eight network ports that are part of the sled itself and not "
                    "on a card. They are SFP28 sockets, each running at 10 or 25 "
                    "gigabits a second, and they belong to the network-optimized "
                    "build. In this twin's example site, two of them carry the "
                    "transport links back toward the operator's network. One goes "
                    "to the centralized unit and is called midhaul, and the other "
                    "is backhaul. The site's timing arrives over those same two "
                    "links. Dell's page does not say whether these ports are run "
                    "by the Ethernet built into the Xeon 6 SoC or by a separate "
                    "controller, so the twin does not say either. Dell sells a "
                    "second build, called flexible, which has two 100-gigabit QSFP "
                    "ports and three PCIe slots in place of these. A sled is one "
                    "build or the other."
                ),
                expert=(
                    "Embedded 8 x SFP28 at 10/25 Gb/s, part of the sled. Two carry "
                    "transport (midhaul to the CU, and backhaul) in the "
                    "illustrative site, and timing arrives on them. Dell does not "
                    "say whether the SoC's Ethernet or a separate controller "
                    "drives them. The flexible build swaps them for two 100 GbE "
                    "QSFP and three PCIe slots; the builds are exclusive."
                ),
            ),
        ),
        SledRegion(
            id="ocp-2", kind="nic", label="OCP · 8x SFP28",
            x=0, y=29, w=12, h=10, description=_OCP_DESC,
        ),
        SledRegion(
            id="mgmt", kind="mgmt", label="iDRAC ports",
            x=0, y=40, w=12, h=6,
            description=L(
                standard=(
                    "The management ports and the controller behind them. iDRAC "
                    "(integrated Dell Remote Access Controller) is the small "
                    "always-on computer that lets an operator power the sled "
                    "on, read its sensors and reinstall it without a site "
                    "visit. Dell's page lists an RJ45 port and a USB-C port for "
                    "iDRAC, a dry-contact input ("
                    + term("dry-contact input", "a pair of terminals that report a switch closing, such as a cabinet door alarm")
                    + "), a "
                    "USB-A port and a Mini-DisplayPort. Like everything else "
                    "that takes a cable, they are on the front. iDRAC is the "
                    "first thing to wake when DC arrives and it stays up "
                    "whether the host is on or off. The DellIDRAC twin in this "
                    "repo covers its bring-up; the R770 twin covers the newer "
                    "design where the controller is a separate card."
                ),
                novice=(
                    "The ports for managing the sled, and the controller they lead "
                    "to. That controller is iDRAC, the integrated Dell Remote "
                    "Access Controller. It is a small computer inside the sled "
                    "that is always on, and it lets an operator switch the sled "
                    "on, read its sensors and reinstall its software without "
                    "anyone travelling to the site. Dell's page lists the ports: a "
                    "network socket (RJ45) and a USB-C port for iDRAC, a USB-A "
                    "port, a Mini-DisplayPort, and a dry-contact input. A "
                    "dry-contact input is a pair of terminals that reports a "
                    "switch closing, for example a cabinet door alarm. All of them "
                    "are on the front, like everything else on this sled that "
                    "takes a cable. iDRAC is the first thing to wake when DC power "
                    "arrives, and it stays up whether the main system is on or "
                    "off. Two other twins in this repo go further: DellIDRAC "
                    "covers how the controller itself starts, and the R770 twin "
                    "covers the newer design in which the controller is a separate "
                    "card."
                ),
                expert=(
                    "iDRAC and its ports: RJ45 and USB-C for iDRAC, dry-contact "
                    "input, USB-A, Mini-DisplayPort (Dell's page), all on the "
                    "front. First up when DC arrives and up regardless of host "
                    "state. See the DellIDRAC twin for bring-up and the R770 twin "
                    "for the controller as a separate card."
                ),
            ),
        ),
        SledRegion(
            id="dimm-a", kind="memory", label="DDR5 · 4 slots",
            x=30, y=1, w=30, h=7, description=_DIMM_DESC,
        ),
        SledRegion(
            id="cores", kind="cores", label="Xeon 6 SoC · cores",
            x=30, y=11, w=20, h=24,
            description=L(
                standard=(
                    "The processor cores of the one Intel Xeon 6 SoC (system on "
                    "a chip: a processor with the platform's other functions in "
                    "the same package). Dell lists two sizes: HCC with up to 40 "
                    "cores, and XCC with up to 72. A reseller's copy of Dell's "
                    "technical guide names the parts (6716P-B at 40 cores and "
                    "235 W, 6766P-B at 64, 6776P-B at 72 and 325 W) and says "
                    "the two larger ones were not available at initial launch. "
                    "Dell says the sled has more than double the processing "
                    "power of the previous generation, by its own analysis. "
                    "The cores run the distributed unit's software: layer 1, "
                    "which is the signal processing for every antenna, and "
                    "layer 2, which schedules who transmits when. Both are "
                    "real-time work measured in fractions of a millisecond, so "
                    "operators dedicate cores to it. Core count is what decides "
                    "how many sectors one sled can carry, and in this twin's "
                    "illustrative site it is the 72-core part that makes one "
                    "sled enough."
                ),
                novice=(
                    "The cores of the sled's single processor, an Intel Xeon 6 "
                    "SoC. SoC means system on a chip: a processor with the "
                    "platform's other functions in the same package. A core is one "
                    "of the units inside it that does the computing. Dell lists "
                    "two sizes, HCC with up to 40 cores and XCC with up to 72. A "
                    "reseller's copy of Dell's technical guide names the parts: "
                    "the 6716P-B with 40 cores at 235 W, the 6766P-B with 64, and "
                    "the 6776P-B with 72 at 325 W. It says the two larger ones "
                    "were not available at initial launch. Dell says the sled has "
                    "more than double the processing power of the previous "
                    "generation, by its own analysis. The cores run the software "
                    "of the distributed unit, the computer that does the radio "
                    "processing at a cell site. That software has two layers. "
                    "Layer 1 is the signal processing for every antenna. Layer 2 "
                    "schedules who transmits when. Both are real-time work "
                    "measured in fractions of a millisecond, so operators set "
                    "cores aside for them. The number of cores decides how many "
                    "sectors one sled can carry. In this twin's illustrative site, "
                    "the 72-core part is what makes one sled enough."
                ),
                expert=(
                    "The Xeon 6 SoC's cores: HCC to 40, XCC to 72 (Dell). Parts "
                    "per the reseller's copy of Dell's technical guide: 6716P-B "
                    "(40 cores, 235 W), 6766P-B (64), 6776P-B (72, 325 W), the "
                    "larger two not available at initial launch. More than double "
                    "the previous generation's processing power, by Dell's own "
                    "analysis. They run DU L1 and L2 on dedicated cores. Core "
                    "count bounds sectors per sled; in the illustrative site the "
                    "72-core part makes one sled enough."
                ),
            ),
        ),
        SledRegion(
            id="vran-boost", kind="accelerator", label="vRAN Boost",
            x=51, y=17, w=9, h=12,
            description=L(
                standard=(
                    "Intel vRAN Boost: the layer-1 accelerator, drawn inside "
                    "the processor package because that is where it is. The "
                    "hardest sum in a distributed unit is forward error "
                    "correction, the coding that lets a phone recover data "
                    "from a noisy signal, and running it on general cores "
                    "costs many of them. Earlier Cloud RAN servers handed it to "
                    "an accelerator on a PCIe card. Intel moved that "
                    "accelerator into the processor one generation before this "
                    "one, in the fourth-generation Xeon with vRAN Boost, and "
                    "the Xeon 6 SoC keeps it there. So the absence of a card is "
                    "inherited, not new with this sled. What it buys is the "
                    "same either way: one fewer part to power, cool and fail, "
                    "and a slot that does not have to exist. The "
                    "network-optimized build drawn here has no PCIe slot at "
                    "all. The description of what the accelerator does is "
                    "general background; the Intel documents this twin tried to "
                    "read could not be opened."
                ),
                novice=(
                    "Intel vRAN Boost is an accelerator: a circuit built for one "
                    "kind of sum, which would otherwise take up ordinary processor "
                    "cores. It is drawn inside the processor package because that "
                    "is where it is. The sum in question is the hardest one in a "
                    "distributed unit: forward error correction, the coding that "
                    "lets a phone recover data from a noisy signal. Doing it on "
                    "general cores uses up many of them. Earlier servers for Cloud "
                    "RAN handed it to an accelerator on an add-in card. Intel "
                    "moved that accelerator into the processor one generation "
                    "before this one, in the fourth-generation Xeon with vRAN "
                    "Boost, and the Xeon 6 SoC keeps it there. So having no card "
                    "is not new with this sled. It is inherited. The benefit is "
                    "the same either way: one fewer part to power, to cool and to "
                    "fail, and a slot that does not need to exist. The "
                    "network-optimized build drawn here has no PCIe slot at all. "
                    "One caution: the account of what the accelerator does is "
                    "general background. The Intel documents this twin tried to "
                    "read could not be opened."
                ),
                expert=(
                    "Intel vRAN Boost, the in-package L1 accelerator. FEC is the "
                    "DU's hardest sum and costly on general cores; formerly a PCIe "
                    "card, integrated in 4th-generation Xeon with vRAN Boost and "
                    "kept in the Xeon 6 SoC, so the missing card is inherited. One "
                    "fewer part to power, cool and fail, and no slot needed; the "
                    "network-optimized build has no PCIe slot. The offload "
                    "description is general background; the Intel documents could "
                    "not be opened."
                ),
            ),
        ),
        SledRegion(
            id="dimm-b", kind="memory", label="DDR5 · 4 slots",
            x=30, y=38, w=30, h=7, description=_DIMM_DESC,
        ),
        SledRegion(
            id="m2", kind="storage", label="M.2 NVMe",
            x=66, y=1, w=14, h=8,
            description=L(
                standard=(
                    "Internal storage: up to three M.2 NVMe drives, not "
                    "hot-swappable, 5.76 TB at most by Dell's page. There are "
                    "no drive bays. A distributed unit stores an operating "
                    "system, a container platform and logs, and nothing else, "
                    "so the front face that a storage server would give to "
                    "drives goes to ports here. A reseller's copy of Dell's "
                    "guide places one drive on the main board for the "
                    "operating system and two on a riser."
                ),
                novice=(
                    "The sled's storage is inside it: up to three M.2 NVMe drives, "
                    "small solid-state drives. They cannot be swapped while the "
                    "sled runs, and by Dell's page they hold 5.76 TB at most. "
                    "There are no drive bays on the front. A distributed unit "
                    "stores only an operating system, a container platform and "
                    "logs. So the front face, which a storage server would fill "
                    "with drives, is given to network ports here. A reseller's "
                    "copy of Dell's guide places one drive on the main board for "
                    "the operating system and two on a riser."
                ),
                expert=(
                    "Up to three internal M.2 NVMe, not hot-swappable, 5.76 TB "
                    "maximum (Dell's page). No drive bays: a DU holds an OS, a "
                    "container platform and logs, so the face goes to ports. One "
                    "on the main board for the OS, two on a riser (reseller's copy "
                    "of Dell's guide)."
                ),
            ),
        ),
        *[
            SledRegion(
                id=f"fan-{i}", kind="cooling", label=f"Fan {i}",
                x=84, y=1 + 11 * (i - 1), w=8, h=10,
                description=_FAN_DESC,
            )
            for i in range(1, 5)
        ],
        SledRegion(
            id="power-in", kind="power", label="DC in",
            x=94, y=14, w=6, h=18,
            description=L(
                standard=(
                    "Where the sled takes power from the chassis. The sled has "
                    "no power supply of its own. The XR8000r chassis holds two "
                    "hot-swap supplies, 1,400 W each on a -48 V DC feed (the "
                    "standard telecom supply voltage, backed by the site's "
                    "batteries), and every sled in the chassis shares them. "
                    "Dell lists no AC option for this sled. A chassis holds two "
                    "half-width 2U sleds, so a site can pair this one with a "
                    "second sled for other work; Dell's blog gives the example "
                    "of a distributed unit on an XR8720t beside edge and AI "
                    "software on an XR8620t. The PhysicsXR app in this repo "
                    "models the XR8000 chassis's heat and power in hostile "
                    "weather."
                ),
                novice=(
                    "Where the sled takes its power from the chassis, the box it "
                    "slides into. The sled has no power supply of its own. The "
                    "XR8000r chassis holds two supplies of 1,400 W each, which can "
                    "be swapped while it runs, and every sled in the chassis "
                    "shares them. They are fed with -48 volts DC, the standard "
                    "supply voltage in telecom, backed by the site's batteries. "
                    "Dell lists no AC option for this sled. A chassis holds two "
                    "sleds, each half its width and 2U high, so a site can put a "
                    "second sled doing other work beside this one. Dell's blog "
                    "gives the example of a distributed unit on an XR8720t next to "
                    "edge and AI software on an XR8620t. The PhysicsXR app in this "
                    "repo models the heat and power of the XR8000 chassis in "
                    "hostile weather."
                ),
                expert=(
                    "Chassis power input; the sled has no PSU. XR8000r: two "
                    "hot-swap 1,400 W supplies on -48 V DC, shared by its sleds; "
                    "no AC option listed. Two half-width 2U sleds per chassis, "
                    "e.g. a DU on an XR8720t beside edge and AI on an XR8620t "
                    "(Dell's blog). PhysicsXR models the XR8000 chassis in hostile "
                    "weather."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Status", value="Announced Sept 30, 2025; Dell stated global availability Q1 2026"),
        Stat(label="Form", value="Half-width 2U sled for the XR8000r chassis; 184.8 x 82.95 x 431.13 mm"),
        Stat(label="Processor", value="One Intel Xeon 6 SoC with vRAN Boost: up to 40 cores (HCC) or 72 (XCC)"),
        Stat(label="Memory", value="4 (HCC) or 8 (XCC) DDR5 RDIMM slots, up to 6,400 MT/s; 384 or 768 GB"),
        Stat(label="Ports, network-optimized", value="8 embedded SFP28 + two OCP cards of 8 SFP28: 24 x 25 GbE, 600 Gb/s"),
        Stat(label="Ports, flexible", value="2 x QSFP 100 GbE and three PCIe Gen5 slots, in place of the above"),
        Stat(label="Network adapter", value="Intel Ethernet E830-XXVDA8F: PTP, PTM, SyncE, hardware timing follower (Dell)"),
        Stat(label="Timing connectors", value="2 x SMA ePPS in/out; 1 x SMA GNSS antenna (optional)"),
        Stat(label="Storage", value="Up to three internal M.2 NVMe, 5.76 TB"),
        Stat(label="Power", value="From the chassis: two shared 1,400 W -48 VDC supplies; no AC option listed"),
        Stat(label="Environment", value="-5 to 55 degrees C; NEBS Level 3 and GR-3108 Class 1 (Dell)"),
        Stat(label="Sectors per sled", value="Not published by Dell; the 3 in the trace is illustrative"),
    ],
    photo=SLED_ILLO,
    sources=[
        SourceLink(
            label="Dell press release, Sept 30, 2025 (single-server claim and its footnote, 72 cores, 24 SFP28, E830, PTP/PTM/SyncE, Q1 2026)",
            url="https://www.dell.com/en-in/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~09~new-dell-poweredge-server-delivers-breakthrough-performance-and-lowers-costs-for-telecom-and-enterprise-edge-deployments.htm",
        ),
        SourceLink(
            label="Dell product page: PowerEdge XR8720t tech specs (sled, HCC/XCC, DIMM slots, port builds, SMA timing connectors, 1,400 W -48 VDC)",
            url="https://www.dell.com/en-ca/shop/ipovw/poweredge-xr8720t",
        ),
        SourceLink(
            label="Dell blog: Breaking the Cloud RAN Complexity Barrier (double the ports, more than double the cores; 16 to 24 ports; two sled types in one chassis)",
            url="https://www.dell.com/en-us/blog/dell-poweredge-xr8720t-breaking-the-cloud-ran-complexity-barrier",
        ),
        SourceLink(
            label="StorageReview: XR8720t announcement coverage (24 SFP28, 600 GbE, 430 mm, NEBS Level 3)",
            url="https://www.storagereview.com/news/dell-poweredge-xr8720t-a-single-server-breakthrough-for-open-ran-cloud-ran-and-edge-ai",
        ),
        SourceLink(
            label="SDxCentral: Dell targets telecom edge deployments (Vodafone on single-server DU consolidation and fronthaul port capacity)",
            url="https://www.sdxcentral.com/news/dell-targets-telecom-edge-deployments-with-new-poweredge-server/",
        ),
        SourceLink(
            label="Edge Industry Review: Dell unveils rugged PowerEdge server for Open RAN and edge AI",
            url="https://www.edgeir.com/dell-unveils-rugged-poweredge-server-to-power-next-gen-open-ran-and-edge-ai-20251013",
        ),
        SourceLink(
            label="ServNet UK: XR8720t datasheet, a reseller's copy of Dell's technical guide (processor parts and launch availability, GNSS and timing module, fans, heater, chassis PSUs)",
            url="https://www.servnetuk.com/datasheet/dell-poweredge-xr8720t",
        ),
        SourceLink(
            label="The Mobile Network: Intel keeps up the vRAN fight with Xeon 6 SoC (vRAN Boost integrated since the Xeon 4 generation; up to 72 cores)",
            url="https://the-mobile-network.com/?p=23176",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
CELLSITE_INTRO_TITLE = L(
    novice="What happens at a phone mast between switching the computer on and the mast going live",
    plain="What happens when a cell site comes up on a single server",
    standard="What happens when a Cloud RAN cell site comes up on one sled",
    technical="XR8720t cell-site bring-up: power, boot, timing lock, fronthaul, layer 1, on air",
    expert="XR8720t DU bring-up trace",
)

CELLSITE_INTRO = L(
    novice=(
        "At the foot of a phone mast there is a computer that does the "
        "arithmetic behind every call and download the mast carries. Here "
        "that computer is a single Dell server sled. When it is switched "
        "on, it starts up like any computer, and then does three things an "
        "ordinary server never has to. It sets its clock from the network "
        "to within a tiny fraction of a second. It connects to each radio "
        "on the mast. And it starts the software that turns data into "
        "radio signals. Only after all three does the mast begin "
        "transmitting. Play the timeline and watch which parts light up, "
        "and notice that the clock is set before any radio speaks."
    ),
    plain=(
        "The XR8720t is one server sled doing the job of a cell site's "
        "distributed unit (DU). When DC power arrives, the management "
        "controller wakes, then the processor boots and starts the DU "
        "software. Before anything is transmitted, the sled's clock locks "
        "to the network's timing source. Then the links to the radios come "
        "up on the front ports, the signal-processing software starts on "
        "the cores and the built-in accelerator, and the sectors go on "
        "air. Play the trace and watch each stage light the part it runs "
        "on. The sector count and the timings are illustrative."
    ),
    standard=(
        "The XR8720t is a single sled acting as a Cloud RAN distributed "
        "unit (DU). When -48 V DC is applied, iDRAC wakes on standby "
        "power; then the Xeon 6 SoC trains its memory and boots a "
        "real-time operating system and the DU software. The sled's clock "
        "then locks to the network timing source, first in frequency over "
        "SyncE and then in phase and time over PTP, which is the longest "
        "wait in the trace. Only with the clock locked do the fronthaul "
        "links to the radios come into use, layer 1 start on the cores and "
        "the vRAN Boost accelerator, and the sectors transmit. Three "
        "counters carry the argument: accelerator cards, which stays 0; "
        "servers per site, which is computed and comes to 1; and unsynced "
        "sectors, which stays 0. Sector count, site demand, watts and "
        "timings are illustrative."
    ),
    technical=(
        "DU bring-up on one XR8720t: -48 VDC and iDRAC standby, POST with "
        "DDR5 training, real-time OS and DU software from M.2, SyncE "
        "frequency lock, PTP phase lock (max dwell), fronthaul links on "
        "the SFP28 ports, layer 1 on the cores with integrated vRAN Boost, "
        "three sectors on air (illustrative). acceleratorCards is counted "
        "from the fitted cards, serversPerSite computed from illustrative "
        "site demand against sourced sled capacity, unsyncedSectors from "
        "the lock flag. Order is the twin's reading; watts and timings are "
        "illustrative."
    ),
    expert=(
        "DU bring-up: DC, POST, RT OS, SyncE, PTP lock, fronthaul, L1 on "
        "vRAN Boost, on air. acceleratorCards 0, serversPerSite 1, "
        "unsyncedSectors 0."
    ),
)
