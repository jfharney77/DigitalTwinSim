"""Server-anatomy data: a PowerEdge R9810 (2U, one socket), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a top-down look into the 2U chassis, front at the left, on the
same 100 x 46 canvas as the R760 and R770 twins so the three can be compared.
Dell has published no drawing, photo or technical guide for the R9810, so the
arrangement here is this project's: a conventional 2U layout with the one
thing the announcement does state, a single processor socket, placed where
it carries the lesson.

The geometry lessons, all pinned by tests: there is exactly one processor;
it sits on the chassis centre line, where a two-socket board has the gap
between its processors; every memory bank touches that one processor with
nothing but memory in between, and the banks mirror each other across it;
and there is no region, and no region kind, for a link between sockets.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import NodeAnatomy, NodeRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
NODE_ILLO = Photo(
    url="/r9810-one-socket.svg",
    caption=(
        "One socket with all sixteen memory channels on it, beside a "
        "two-socket layout whose processors each own half the memory and "
        "meet over a link."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

#: Channels drawn per memory bank. Four banks, so sixteen channels in all,
#: the figure Techzine reports from Intel's Hot Chips 2026 presentation.
CHANNELS_PER_BANK = 4

_FAN_DESC = L(
    standard=(
        "One fan in the wall behind the drive bay, pulling air front to rear "
        "across the drives, the memory, the processor and out past the power "
        "supplies. Dell has not published the R9810's fan count or whether a "
        "liquid-cooled build exists; six fans is this drawing's stand-in, "
        "borrowed from the R770. Dell says only that the 18th generation "
        "comes in air- and liquid-cooled designs. One processor does not mean "
        "a cool server: a single socket carrying up to 192 cores concentrates "
        "its heat in one place instead of two."
    ),
    novice=(
        "One of the fans in the row behind the drive bay. The fans pull "
        "air in at the front of the server and push it across the "
        "drives, the memory and the processor, and out at the back past "
        "the power supplies. Dell has not published how many fans the "
        "R9810 has, or whether there is a version cooled by liquid. The "
        "six fans here are a stand-in copied from the R770. Dell says "
        "only that its 18th generation of servers comes in air-cooled "
        "and liquid-cooled designs. Having one processor does not make "
        "a server run cool. A single processor with up to 192 cores "
        "gives off all its heat in one spot, where a server with two "
        "processors spreads its heat over two."
    ),
    expert=(
        "Fan wall behind the drive bay, front-to-rear airflow. Fan "
        "count and any liquid-cooled build are unpublished; six is a "
        "stand-in from the R770. One socket of up to 192 cores "
        "concentrates the heat in one place."
    ),
)

_DIMM_DESC = L(
    standard=(
        "One of four banks of memory, drawn as four channels each: sixteen "
        "channels in all, every one wired to the same processor. A memory "
        "channel is "
        + term(
            "memory channel",
            "an independent path between the processor and its memory "
            "modules",
        )
        + "; more channels means more data can move at once. Techzine "
        "reports that Intel described Diamond Rapids at Hot Chips 2026 with 16 "
        "channels at 12,800 MT/s (megatransfers per second), and Dell's press "
        "release gives the R9810 the same 12,800 MT/s, which it says is double "
        "its 17th-generation servers. For comparison, the two-socket R770 also "
        "has sixteen channels, but eight belong to each processor, at up to "
        "6,400 MT/s. Dell has not published how many module slots the R9810 "
        "has, what module type reaches that speed, or its maximum capacity; "
        "the 1,024 GB in the trace is illustrative."
    ),
    novice=(
        "One of four groups of memory. Each group is drawn as four "
        "channels, which makes sixteen channels in all, and every one "
        "is wired to the same processor. A memory channel is an "
        "independent path between the processor and its memory modules. "
        "With more channels, more data can move at the same moment. "
        "Techzine reports that Intel described the Diamond Rapids "
        "processor at the Hot Chips 2026 conference as having 16 "
        "channels at 12,800 MT/s (megatransfers per second, a measure "
        "of memory speed). Dell's press release gives the R9810 the "
        "same 12,800 MT/s and says that is double the speed of its "
        "17th-generation servers. For comparison, the R770 also has "
        "sixteen channels, but it has two processors and eight channels "
        "belong to each, at up to 6,400 MT/s. Dell has not published "
        "how many module slots the R9810 has, what kind of module "
        "reaches that speed, or the most memory it can hold. The 1,024 "
        "GB in the trace is an example."
    ),
    expert=(
        "One of four banks of four channels: sixteen, all on one "
        "processor. Techzine (Hot Chips 2026): 16 channels at 12,800 "
        "MT/s; Dell states the same rate, double 17G. The 2S R770 has 8 "
        "per processor at up to 6,400 MT/s. Slot count, module type and "
        "maximum capacity unpublished; 1,024 GB is illustrative."
    ),
)

_PSU_DESC = L(
    standard=(
        "One of two hot-swap power supplies, drawn in the rear corners as on "
        "the R770. A supply has a small standby output, live whenever AC is "
        "present, and a main output that turns on when the server is told to "
        "power up. Dell has not published the R9810's supply ratings or "
        "count; two is the usual redundant pair and is this drawing's "
        "assumption, and every wattage in the trace is illustrative."
    ),
    novice=(
        "One of two power supplies, drawn in the back corners as they "
        "are on the R770. Hot-swap means one can be pulled out and "
        "replaced while the server keeps running on the other. Each "
        "supply has two outputs. A small standby output is on whenever "
        "the server is plugged in, and it keeps the management "
        "controller awake. The main output comes on only when the "
        "server is told to start. Dell has not published how many "
        "supplies the R9810 has or how powerful they are. This drawing "
        "assumes the usual pair, where either one can run the server "
        "alone. Every wattage in the trace is an example."
    ),
    expert=(
        "One of two hot-swap supplies, placed as on the R770: standby "
        "output live on AC, main output on power-up. Ratings and count "
        "unpublished; a redundant pair is assumed and every wattage is "
        "illustrative."
    ),
)

_RISER_DESC = L(
    standard=(
        "A PCIe riser: "
        + term(
            "PCIe riser",
            "a small board that turns connectors on the main board "
            "into card slots at the rear",
        )
        + ". Dell's one line on the subject is that "
        "the R9810 comes 'with PCIe expansion'; slot counts and PCIe "
        "generation are unpublished. Techzine reports Intel describing 128 "
        "lanes of PCIe Gen6 on the processor. What the twin shows is "
        "structural and does not depend on those numbers: with one socket, "
        "every lane starts at the same processor, so no card is nearer to one "
        "half of the cores than the other. In a two-socket server each slot "
        "belongs to one socket, and a thread on the other socket reaches the "
        "card across the inter-socket link."
    ),
    novice=(
        "A PCIe riser is a small board that turns connectors on the "
        "main board into slots at the back of the server, where add-in "
        "cards plug in. PCIe is the standard connection those cards "
        "use. The only thing Dell has said is that the R9810 comes "
        "'with PCIe expansion'. It has not published the number of "
        "slots or the PCIe version. Techzine reports that Intel "
        "described the processor as having 128 lanes of PCIe Gen6, "
        "where a lane is one data path. What this twin shows does not "
        "depend on those numbers. With one socket, every lane starts at "
        "the same processor, so no card is closer to one half of the "
        "cores than to the other half. In a server with two sockets, "
        "each slot is wired to one of them. A program running on the "
        "other processor can reach the card only across the link "
        "between the two."
    ),
    expert=(
        "PCIe riser: board connectors to rear slots. Dell says only "
        "'with PCIe expansion'; slot count and generation unpublished. "
        "Techzine reports 128 lanes of Gen6. Structurally, every lane "
        "roots at the one processor; on 2S each slot belongs to a "
        "socket."
    ),
)

ANATOMY = NodeAnatomy(
    id="r9810",
    name="PowerEdge R9810 · 2U server with one socket",
    vendor="Dell Technologies",
    form_factor="2U rack server, one processor socket",
    generation="18th-generation PowerEdge (Intel Diamond Rapids); announced, on sale in 2027 per Dell",
    year=2026,
    width=100,
    height=46,
    overview=L(
        novice=(
            "Most rack servers have two processors. Each processor has its "
            "own memory beside it, and the two are joined by a link so they "
            "can work as one computer. That arrangement has a cost. When a "
            "program running on one processor needs data that sits in the "
            "other processor's memory, the request has to travel across the "
            "link, which is slower than reaching memory next door. The "
            "operating system spends effort trying to keep each program "
            "close to its own data, and does not always manage it. This "
            "server has one processor. Dell announced it in May 2026 and "
            "says it will go on sale in 2027, so nobody outside Dell has "
            "used one yet, and many details are not public. What is public "
            "is the shape: one socket, built for an Intel processor that "
            "Dell says has up to 192 cores, more than two processors of the "
            "previous server could hold. With one processor there is no "
            "link and no far side. Every core is the same distance from all "
            "of the memory. This simulation starts the server, loads a "
            "program onto it, and counts how many memory requests cross "
            "from one processor to another. The count is zero, and next to "
            "it is the count for the same program on a two-processor "
            "machine, which is not."
        ),
        plain=(
            "The PowerEdge R9810 is a 2U server with a single processor "
            "socket, announced by Dell in May 2026 for Intel's next server "
            "processor, codenamed Diamond Rapids. Dell says it will be "
            "available in 2027; there is no spec sheet yet. Dell's release "
            "says the processor scales to 192 cores, against 128 per socket "
            "for the previous generation, and that memory runs at up to "
            "12,800 MT/s, twice the earlier speed. A two-socket server "
            "gives each processor its own memory and joins the two with a "
            "link. The operating system sees two NUMA (non-uniform memory "
            "access) nodes, and a thread that touches memory on the other "
            "node pays for the trip. With one socket there is one node and "
            "no link. The trace powers the server on, places a workload, "
            "and counts memory accesses that cross a socket boundary: zero "
            "here, and about a third for the same workload on a two-socket "
            "machine of the same size, by the twin's illustrative model."
        ),
        standard=(
            "The PowerEdge R9810 is, in Dell's words, a high-end "
            "single-socket 2U server for Intel's next-generation server "
            "processor, codenamed Diamond Rapids. Dell announced it at "
            "Dell Technologies World on May 19, 2026 and states it will be "
            "available in 2027; no spec sheet, technical guide or product "
            "page exists yet, and this twin says so wherever it stands in "
            "for an unpublished figure. What Dell does state: double the "
            "memory bandwidth (memory at up to 12,800 MT/s against its "
            "17th-generation servers), more cache, and up to 50% more "
            "cores, 192 against the 128 per socket of the previous Xeon. "
            "The idea this twin is built around is the socket count. A "
            "two-socket server is two processors, each with its own memory "
            "channels, joined by an inter-socket link, and the operating "
            "system sees it as two NUMA (non-uniform memory access) nodes. "
            "A thread on one socket that touches a page on the other "
            "crosses the link, and schedulers, allocators and "
            "administrators spend effort keeping that rare. Here the second "
            "socket is deleted, not left empty: sixteen memory channels and "
            "every PCIe lane hang off one processor, the firmware describes "
            "one node, and there is no link to cross. The trace runs the "
            "same workload through the same placement model on this "
            "machine and on a two-socket counterfactual of equal size. "
            "crossSocketAccessesM is zero on every step because the model "
            "has only one socket to place things on. The honest limits are "
            "in the copy too: a single large processor can still be split "
            "into sub-NUMA clusters by a firmware option, licences counted "
            "per core do not shrink, and a one-socket server cannot grow "
            "into a two-socket one."
        ),
        technical=(
            "R9810: 2U, 1S, Intel Diamond Rapids (P-core), 18th-generation "
            "PowerEdge. Announced May 19, 2026; Dell states availability "
            "in 2027. No spec sheet. Dell's claims: memory up to 12,800 "
            "MT/s (2x its 17G servers), more cache, up to 192 cores vs 128 "
            "per socket on Granite Rapids. Intel at Hot Chips 2026, per "
            "Techzine: 16 memory channels, 128 PCIe Gen6 lanes, up to 256 "
            "cores for the family. The twin's subject is topology: one "
            "socket, so no inter-socket link, one NUMA node with sub-NUMA "
            "clustering off, all channels and all PCIe roots on one "
            "package. The trace places a 160-thread workload with a "
            "first-touch model on this machine and on a 2 x 96-core "
            "counterfactual; crossSocketAccessesM is computed and is 0, "
            "the counterfactual's share is 35% rising to 41% after thread "
            "migration (illustrative workload mix). Slot counts, DIMM "
            "type, TDP, PSUs, fans, drive bays and the management "
            "controller's version are unpublished."
        ),
        expert=(
            "R9810: 2U 1S Diamond Rapids, announced May 2026, Dell says "
            "2027. Up to 192 cores, 12,800 MT/s (Dell); 16 channels "
            "(Intel via Techzine). One socket: no inter-socket link, one "
            "NUMA node (SNC off). Cross-socket accesses computed 0; 2S "
            "counterfactual 35-41% (illustrative). Most specs unpublished."
        ),
    ),
    regions=[
        NodeRegion(
            id="drive-bay", kind="storage", label="Drive bay",
            x=0, y=0, w=9, h=46,
            description=L(
                standard=(
                    "The front drive bay and its backplane. Dell has published "
                    "nothing about the R9810's drive options: not the count, "
                    "the form factor or the interface. The bay is drawn "
                    "because a 2U server has one, and the trace lights it when "
                    "the firmware finds the drives. Like every other PCIe "
                    "device in this server, NVMe (Non-Volatile Memory Express) "
                    "drives would attach to the one processor, so storage "
                    "interrupts and the threads that handle them are always on "
                    "the same socket as the data they copy."
                ),
                novice=(
                    "The bay at the front that holds the drives, and the board "
                    "behind it that they plug into. Dell has published nothing "
                    "about the R9810's drives: not how many, not their shape and "
                    "not how they connect. The bay is drawn because every server of "
                    "this height has one, and the trace lights it up when the "
                    "firmware finds the drives. NVMe (Non-Volatile Memory Express) "
                    "drives are fast solid-state drives that connect over PCIe, the "
                    "same connection add-in cards use. Like every other PCIe device "
                    "in this server, they would be wired to the one processor. So "
                    "the programs that handle the drives always run on the same "
                    "processor as the data they are copying."
                ),
                expert=(
                    "Front bay and backplane. Count, form factor and interface "
                    "unpublished; drawn because a 2U server has one. NVMe attaches "
                    "over PCIe to the one processor, so storage interrupts and "
                    "their threads are always local to the data."
                ),
            ),
        ),
        *[
            NodeRegion(
                id=f"fan-{i}", kind="cooling", label=f"Fan {i}",
                x=11, y=round(0.3 + 7.6 * (i - 1), 2), w=5, h=6.8,
                description=_FAN_DESC,
            )
            for i in range(1, 7)
        ],
        NodeRegion(
            id="dimm-a", kind="memory", label="Memory · channels 1-4",
            x=18, y=0.5, w=40, h=6, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="dimm-b", kind="memory", label="Memory · channels 5-8",
            x=18, y=7, w=40, h=6, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="cpu", kind="cpu", label="Diamond Rapids · the one socket",
            x=27, y=14.5, w=22, h=17,
            description=L(
                standard=(
                    "The server's only processor socket, built for the Intel "
                    "server processor codenamed Diamond Rapids. Dell's press "
                    "release says the processor uses P-cores (performance "
                    "cores) and scales to 192 of them, against 128 per socket "
                    "for the previous generation, Granite Rapids. Techzine "
                    "reports that Intel's Hot Chips 2026 talk described up to "
                    "256 cores for the family, so the two figures differ; the "
                    "twin uses Dell's, since it is Dell's statement about this "
                    "server. For scale, the two-socket R770 tops out at 86 "
                    "P-cores per processor, 172 in the box. The socket is "
                    "drawn on the chassis centre line, where a two-socket "
                    "board has the space between its processors and the link "
                    "that joins them. Here there is nothing to join. The "
                    "socket's pin count, the processor's power draw and its "
                    "launch date are not published by Dell or confirmed by "
                    "Intel in the sources this twin read; press leaks suggest "
                    "a very large socket and about 500 W."
                ),
                novice=(
                    "This is the server's only processor socket, the seat on the "
                    "main board that holds the processor. It is made for the Intel "
                    "server processor with the code name Diamond Rapids. Dell's "
                    "press release says the processor uses P-cores (performance "
                    "cores, Intel's full-speed cores) and has up to 192 of them. "
                    "The previous generation, Granite Rapids, had up to 128 in each "
                    "socket. Techzine reports that Intel's talk at Hot Chips 2026 "
                    "described up to 256 cores for this family of processors, so "
                    "the two figures do not match. The twin uses Dell's figure, "
                    "because it is Dell's statement about this server. For a sense "
                    "of scale, the R770 has two sockets with up to 86 P-cores in "
                    "each, 172 in the whole server. The socket is drawn on the "
                    "centre line of the case. On a board with two sockets, that is "
                    "where the gap between the processors is, along with the link "
                    "that joins them. Here there is nothing to join. Dell has not "
                    "published the number of pins in the socket, the power the "
                    "processor draws or the date it goes on sale, and Intel has not "
                    "confirmed them in any source this twin read. Press leaks "
                    "suggest a very large socket and about 500 W."
                ),
                expert=(
                    "The only socket, for Intel Diamond Rapids. Dell: P-cores, up "
                    "to 192 against Granite Rapids' 128 per socket. Techzine "
                    "reports up to 256 for the family from Hot Chips 2026; the twin "
                    "uses Dell's. R770 for scale: 86 P-cores per processor, 172 per "
                    "box. Drawn on the centre line, where a 2S board has its "
                    "inter-socket link. Pin count, power and launch date "
                    "unconfirmed; leaks suggest about 500 W."
                ),
            ),
        ),
        NodeRegion(
            id="dimm-c", kind="memory", label="Memory · channels 9-12",
            x=18, y=33, w=40, h=6, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="dimm-d", kind="memory", label="Memory · channels 13-16",
            x=18, y=39.5, w=40, h=6, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=62, y=0, w=38, h=8.5, description=_PSU_DESC,
        ),
        NodeRegion(
            id="riser-1", kind="riser", label="PCIe riser",
            x=64, y=9.5, w=36, h=5.5, description=_RISER_DESC,
        ),
        NodeRegion(
            id="ocp-nic", kind="network", label="OCP NIC 3.0",
            x=64, y=16, w=36, h=4.5,
            description=L(
                standard=(
                    "A network card in the Open Compute Project's NIC 3.0 "
                    "form factor, the small hot-pluggable card Dell's current "
                    "servers use for their main network ports. That the "
                    "R9810 has one is this drawing's assumption from the "
                    "R770; Dell has not said. A network card is where "
                    "socket count shows up most in practice. On a two-socket "
                    "server the card belongs to one socket, and packets "
                    "handled by threads on the other cross the link twice. "
                    "Administrators pin network threads to the card's socket "
                    "to avoid it. With one socket there is nothing to pin."
                ),
                novice=(
                    "A network card built to a shared standard called OCP NIC 3.0, "
                    "from the Open Compute Project. It is the small card, "
                    "replaceable while the server is running, that Dell's current "
                    "servers use for their main network ports. That the R9810 has "
                    "one is an assumption this drawing takes from the R770. Dell "
                    "has not said. A network card is where the number of sockets is "
                    "noticed most often in real use. In a server with two sockets "
                    "the card is wired to one of them. When a program on the other "
                    "processor handles network traffic, each packet of data crosses "
                    "the link between the processors on the way in and again on the "
                    "way out. Administrators avoid that by tying the network "
                    "programs to the processor the card is wired to. With one "
                    "socket there is nothing to tie."
                ),
                expert=(
                    "OCP NIC 3.0, assumed from the R770; Dell has not said. On 2S "
                    "the card belongs to one socket and packets handled on the "
                    "other cross the link twice, hence pinning. With one socket "
                    "there is nothing to pin."
                ),
            ),
        ),
        NodeRegion(
            id="boss", kind="boot", label="Boot module",
            x=64, y=21.5, w=36, h=3.5,
            description=(
                "A mirrored pair of small solid-state drives that holds "
                "the operating system, kept apart from the data drives at "
                "the front. Dell's current servers use a module it calls "
                "BOSS (Boot Optimized Storage Solution) for this. Whether "
                "the R9810 uses the same module is unpublished; it is "
                "drawn so the trace has somewhere to boot from."
            ),
        ),
        NodeRegion(
            id="idrac", kind="management", label="iDRAC",
            x=64, y=26, w=36, h=4.5,
            description=L(
                standard=(
                    "The management controller: a small separate computer "
                    "that wakes on standby power, lets an administrator "
                    "reach the server remotely, and powers the main system on "
                    "and off. Dell calls its controllers iDRAC (integrated "
                    "Dell Remote Access Controller). The 17th-generation "
                    "R770 carries iDRAC10 on a separate card, and that "
                    "server's twin is about what the card does before the "
                    "host gets power. Dell has not said which version the "
                    "18th generation uses or whether it is a separate card; "
                    "Impress Cloud Watch reports that resistance to attack by "
                    "quantum computers is among the generation's stated "
                    "security features. This twin draws the controller and "
                    "leaves its story to the R770's."
                ),
                novice=(
                    "The management controller is a small, separate computer inside "
                    "the server. It wakes up as soon as the server is plugged in, "
                    "before the main system is switched on. It lets an "
                    "administrator reach the server from far away, and it is what "
                    "turns the main system on and off. Dell calls its controllers "
                    "iDRAC, short for integrated Dell Remote Access Controller. The "
                    "17th-generation R770 has version iDRAC10 on a card of its own, "
                    "and that server's twin is about what the card does before the "
                    "rest of the server gets power. Dell has not said which version "
                    "the 18th generation uses or whether it is a separate card. The "
                    "news site Impress Cloud Watch reports that protection against "
                    "attack by quantum computers is one of the security features "
                    "Dell has stated for the generation. This twin draws the "
                    "controller and leaves its story to the R770 twin."
                ),
                expert=(
                    "Management controller on standby power: remote access and host "
                    "power control. iDRAC10 on a separate card on the 17G R770, "
                    "whose twin tells that story. 18G version and packaging "
                    "unstated; Impress Cloud Watch reports post-quantum resistance "
                    "among the generation's security features."
                ),
            ),
        ),
        NodeRegion(
            id="riser-2", kind="riser", label="PCIe riser",
            x=64, y=31.5, w=36, h=5, description=_RISER_DESC,
        ),
        NodeRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=62, y=37.5, w=38, h=8.5, description=_PSU_DESC,
        ),
    ],
    stats=[
        Stat(label="Status", value="Announced May 19, 2026. Dell: available in 2027. No spec sheet yet"),
        Stat(label="Sockets", value="1 (Dell: high-end, single-socket 2U)"),
        Stat(label="Processor", value="Intel Diamond Rapids, P-cores; up to 192 cores (Dell's footnote)"),
        Stat(label="Memory speed", value="Up to 12,800 MT/s, double Dell's 17th generation (Dell)"),
        Stat(label="Memory channels", value="16 (Intel at Hot Chips 2026, per Techzine); slot count unpublished"),
        Stat(label="Inter-socket links", value="0: there is no second socket to link to"),
        Stat(label="NUMA nodes", value="1 with sub-NUMA clustering off (the twin's model)"),
        Stat(label="Expansion", value="Dell: 'with PCIe expansion'. Slots and generation unpublished"),
        Stat(label="Drives, fans, supplies", value="Unpublished; drawn as a conventional 2U (illustrative)"),
        Stat(label="Compared with", value="R770: 2 sockets, up to 86 P-cores each, 8 channels each at 6,400 MT/s"),
    ],
    photo=NODE_ILLO,
    sources=[
        SourceLink(
            label="Dell press release, May 19, 2026: R9810 single-socket 2U, Diamond Rapids, 12,800 MT/s, 192 vs 128 cores, available 2027",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~05~dell-technologies-reimagines-the-modern-data-center-for-the-ai-era.htm",
        ),
        SourceLink(
            label="heise online: Dell PowerEdge 18th generation (R9810 on Diamond Rapids; no date given for it)",
            url="https://heise.de/-11303892",
        ),
        SourceLink(
            label="Impress Cloud Watch (Japanese): 18th-generation PowerEdge, R9810 as the P-core Diamond Rapids model",
            url="https://cloud.watch.impress.co.jp/docs/event/2110149.html",
        ),
        SourceLink(
            label="Techzine: Intel at Hot Chips 2026 on Diamond Rapids (16 channels at 12,800 MT/s, 128 PCIe Gen6 lanes, up to 256 cores)",
            url="https://www.techzine.eu/news/infrastructure/143845/intel-unveils-diamond-rapids-256-cores-on-its-own-18a-p-process/",
        ),
        SourceLink(
            label="StorageReview: Dell PowerEdge R770 review (the two-socket comparison: sockets, cores, memory)",
            url="https://www.storagereview.com/review/dell-poweredge-r770-review-modular-powerful-and-ai-ready",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
PLACEMENT_INTRO_TITLE = L(
    novice="What changes when a server has one processor and not two",
    plain="What a server with one socket does not have to do",
    standard="What happens when a workload lands on a server with one socket",
    technical="R9810: bring-up, topology, placement, and the crossings that are absent",
    expert="R9810 one-socket placement trace",
)

PLACEMENT_INTRO = L(
    novice=(
        "A server with two processors is two computers trying to behave "
        "as one. Each has its own memory, and when a program on one needs "
        "data held by the other, the request crosses a link between them "
        "and takes longer. This server has one processor, so there is no "
        "other side. Play the timeline. The server starts, tests its "
        "memory, and tells its operating system what shape it is. Then a "
        "program is loaded and run, and a counter shows how many memory "
        "requests crossed between processors. Beside it is the same count "
        "for a two-processor machine. Dell has announced this server but "
        "does not sell it yet, so the timings and loads are illustrative."
    ),
    plain=(
        "The R9810 has one processor socket. The trace powers it on, "
        "trains sixteen memory channels that all belong to that socket, "
        "and has the firmware describe the machine to the operating "
        "system as one NUMA node. Then a workload is placed and run. The "
        "counter to watch is cross-socket accesses: memory accesses whose "
        "thread and page sit on different sockets. It is computed by a "
        "placement model and is zero here. The same model on a two-socket "
        "machine gives about a third. The server is announced, not "
        "shipping; figures marked illustrative are the twin's."
    ),
    standard=(
        "The R9810 is announced, not shipping: Dell says 2027, and "
        "publishes a socket count, a memory speed and a core count but no "
        "spec sheet. The trace takes that one-socket machine from no AC "
        "to a running workload. Memory training covers sixteen channels "
        "on one processor and is the long stage. The firmware then "
        "publishes the machine's topology, one socket and one NUMA node, "
        "and a 160-thread workload is placed by a first-touch model. "
        "crossSocketAccessesM counts accesses whose thread and page are "
        "on different sockets; it is computed on every step and is zero. "
        "The cf fields run the same workload through the same model on a "
        "two-socket counterfactual of equal size. The workload mix, "
        "watts and timings are illustrative."
    ),
    technical=(
        "Announced May 2026, Dell says 2027; no spec sheet. Trace: "
        "standby, main rails, 16-channel training (max cycleCost), PCIe "
        "enumeration, topology tables (1 socket, 1 node, SNC off), OS "
        "boot, first-touch placement of 160 threads, run, migration. "
        "crossSocketAccessesM computed, 0 throughout; cf* fields are a "
        "2 x 96-core counterfactual through the same model. Workload mix, "
        "watts and timings illustrative."
    ),
    expert=(
        "R9810 (announced, 2027 per Dell): bring-up to placed workload. "
        "Cross-socket accesses computed 0; 2S counterfactual alongside. "
        "Illustrative numbers."
    ),
)
