"""Anatomy data: a PowerEdge XR9700 on its pole, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: favor a correct mental model over exact millimetres (project
scope guardrail). Dell has published the box's volume (15 litres), its
ratings and its processor family, and not its internal layout, so this is a
logical cross-section and not a teardown.

The view is a section through the box, mounted on a pole at the left with
the weather at the right. One large region, the enclosure, is the sealed
IP66 shell; every part that turns electricity into heat is drawn inside it,
bonded to a cold plate that runs across the middle. A pump at the end of
the plate pushes coolant through the wall to the outer heat exchanger,
which is the only thing drawn between the enclosure and the outside air.
The only other things that touch the wall are the sealed cable entries
along the bottom.

Geometry lessons, pinned by tests/test_anatomy.py. First, what is missing:
no region of any fan, vent or filter kind exists, and the outside air never
touches the enclosure. Second, the single exit: the exchanger sits strictly
between the enclosure and the ambient region and spans the enclosure's full
height. Third, the route: every hot part inside sits against the cold
plate, and the plate, the pump and the exchanger form one line to the
outside.
"""

from __future__ import annotations

from .leveling import L
from .models import BoxAnatomy, BoxRegion, SourceLink, Stat

#: Dell's figures (press release of February 25, 2026, as reported).
RATED_MIN_C = -40.0
RATED_MAX_C = 46.0
MAX_SECTORS = 15
VOLUME_LITRES = 15

ANATOMY = BoxAnatomy(
    id="xr9700",
    name="PowerEdge XR9700 · sealed outdoor server",
    vendor="Dell Technologies",
    form_factor="15-litre fully enclosed outdoor server, IP66, closed-loop liquid-cooled; pole, wall or rooftop mount",
    generation="PowerEdge XR-Series; announced February 25, 2026, Dell said globally available 2H 2026",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "Most computers are cooled by blowing air over their hot parts. "
            "That works in an office or a data centre, where the air is "
            "clean and cool. It does not work on a pole beside a road, "
            "where the air carries dust, rain, salt and insects, and where "
            "it can be 40 degrees below freezing in winter. The Dell "
            "PowerEdge XR9700 is a small server (a computer that runs "
            "services for other machines) built for exactly that place. It "
            "sits next to a mobile phone mast and does the computing the "
            "mast's radios need. Its answer to the weather is to be sealed "
            "shut. No outside air ever goes through it. Inside, a liquid "
            "runs in a closed circle: it picks up heat from the hot chips, "
            "a pump pushes it to a metal heat exchanger on the outside of "
            "the box, the heat passes into the outside air there, and the "
            "cooled liquid comes back. In the drawing, the big rectangle is "
            "the sealed box, the strip on its right is that outer heat "
            "exchanger, and the outside air is further right again. Notice "
            "that the outside air never touches the box itself. The price "
            "of sealing a computer like this is that the weather is the "
            "only thing it can give its heat to, so the hottest afternoon "
            "it is rated for, 46 °C, is a real limit. For the coldest "
            "mornings it has a heater. Dell announced this machine in "
            "February 2026 and said it would go on sale in the second half "
            "of 2026; we could not confirm that it has shipped, so read "
            "this as a model of the design."
        ),
        plain=(
            "The PowerEdge XR9700 is a small outdoor server for the cell "
            "site: it mounts on a pole, a wall or a rooftop next to the "
            "antennas and runs the radio network's software there, with no "
            "cabinet or shelter around it. Ordinary servers are cooled by "
            "fans pulling room air through the chassis, which outdoors "
            "would pull in dust, rain and salt. This one is fully sealed "
            "instead (rated IP66: dust-tight and proof against strong "
            "water jets). Heat leaves by a closed liquid loop: coolant "
            "picks it up at a cold plate bonded to the hot parts, a pump "
            "carries it to a heat exchanger on the outside of the box, and "
            "the exchanger hands it to the outside air. In the drawing the "
            "sealed enclosure is the big rectangle, the exchanger is the "
            "strip on its right, and outside air never touches the "
            "enclosure. The cost is that outdoor air is the only heat sink "
            "there is, so the top of Dell's rated range, 46 °C, is the "
            "point of least margin; at the bottom, -40 °C, a heater module "
            "warms the electronics. Announced February 25, 2026, with "
            "availability stated for the second half of 2026; shipment is "
            "not confirmed here."
        ),
        standard=(
            "The PowerEdge XR9700 is Dell's outdoor server for the far "
            "edge of a mobile network: a 15-litre box that mounts on a "
            "utility pole, a rooftop or a building wall and runs Cloud RAN "
            "or Open RAN software (the radio access network's baseband "
            "processing, done on a general-purpose server and not in a "
            "dedicated appliance) and edge AI, with no cabinet or shelter. "
            "It is built on an Intel Xeon 6 SoC with vRAN Boost, Intel's "
            "integrated acceleration for the radio's signal-processing "
            "math, and Dell says one server can carry up to 15 5G sectors "
            "depending on configuration. Its one idea is a seal. The "
            "enclosure is rated IP66 (dust-tight, and proof against "
            "powerful water jets) and certified to Telcordia GR-3108 Class "
            "4, the outdoor-equipment class for gear exposed directly to "
            "the weather; no outside air passes over the electronics. Heat "
            "leaves by a closed coolant loop: a cold plate collects it "
            "from the hot parts, a pump carries it through the wall, and "
            "an outer heat exchanger gives it to the outside air. The "
            "drawing is a section through the box, and its geometry is the "
            "argument: every part that makes heat is inside the enclosure, "
            "the exchanger is the only thing between the enclosure and the "
            "air, and nothing but sealed cable entries crosses the wall. "
            "The honest cost is that ambient air is the only heat sink, so "
            "the top of Dell's rated range (-40 to 46 °C) is where the "
            "margin runs out, and at the bottom a heater module warms the "
            "board before it starts. Dell announced the XR9700 on February "
            "25, 2026 and said it would be globally available in the "
            "second half of 2026; this twin could not confirm shipment as "
            "of November 2026, so it models the announced design. The "
            "internal layout, the wattages and the temperatures inside the "
            "box are illustrative: Dell has not published them."
        ),
        technical=(
            "XR9700: 15 L outdoor Cloud RAN / edge AI server, Xeon 6 SoC "
            "with vRAN Boost and AMX, up to 15 5G sectors (Dell, "
            "configuration-dependent). Fully enclosed, IP66, GR-3108 Class "
            "4, rated -40 to 46 °C. Closed coolant loop: cold plate, pump, "
            "outer exchanger to ambient; no outside air crosses the "
            "enclosure, so the heat ledger has one exit and ambient is the "
            "only sink. Heater module for cold start (reported; sequence "
            "is this twin's model). Announced 2026-02-25, GA stated 2H "
            "2026, shipment unconfirmed. Internal layout and thermal "
            "values illustrative."
        ),
        expert=(
            "Sealed IP66 / GR-3108 Class 4 box, 15 L, Xeon 6 SoC + vRAN "
            "Boost, 15 sectors max. Closed loop to an outer exchanger; "
            "ambient is the only sink. -40 to 46 °C. Announced, shipment "
            "unconfirmed; internals illustrative."
        ),
    ),
    regions=[
        # The enclosure comes first so the map draws it underneath what it
        # contains. It is the only region allowed to overlap others.
        BoxRegion(
            id="enclosure", kind="enclosure", label="Sealed enclosure · IP66",
            x=12, y=6, w=50, h=50,
            description=(
                "The shell, and the whole idea. Dell describes the XR9700 "
                "as fully enclosed and rates it IP66: the first 6 means "
                "dust-tight, the second means it withstands powerful water "
                "jets from any direction. It is also certified to GR-3108 "
                "Class 4, the Telcordia class for equipment that sits "
                "outdoors with no cabinet around it. There is no vent, no "
                "filter and no fan pulling outside air through it, so "
                "dust, rain, salt and insects have no way in. The same "
                "wall that keeps the weather out keeps the heat in, which "
                "is why everything inside is bonded to a cold plate and "
                "the heat leaves as warm liquid, through the wall, to the "
                "exchanger on the right. Dell quotes the volume as 15 "
                "litres; a trade report gives the weight as about 18 kg."
            ),
        ),
        BoxRegion(
            id="soc", kind="soc", label="Xeon 6 SoC · vRAN Boost",
            x=16, y=12, w=18, h=16,
            description=(
                "The processor: an Intel Xeon 6 SoC (system on chip: "
                "processor cores, network controllers and accelerators in "
                "one package). vRAN Boost is Intel's name for the "
                "accelerator built into the chip that does forward error "
                "correction, the heaviest arithmetic in a 5G radio's "
                "baseband, without a separate card. Intel AMX (Advanced "
                "Matrix Extensions) is the instruction set the same chip "
                "uses for AI inference. This is the largest source of heat "
                "in the box, and it sits directly on the cold plate. Core "
                "count and power for the XR9700's configurations are not "
                "published; the wattage in the trace is illustrative."
            ),
        ),
        BoxRegion(
            id="memory", kind="memory", label="DDR5",
            x=36, y=12, w=8, h=16,
            description=(
                "The server's memory. Dell has not published the XR9700's "
                "memory configuration. It is drawn against the cold plate "
                "because in a sealed box there is no air stream to carry "
                "its heat anywhere else: whatever warms the air inside "
                "still has to reach the wall or the plate to leave."
            ),
        ),
        BoxRegion(
            id="fronthaul", kind="network", label="Fronthaul",
            x=46, y=12, w=10, h=16,
            description=(
                "The Ethernet ports to the radios and to the rest of the "
                "network. Fronthaul is the link between this server, which "
                "does the baseband processing, and the radio units on the "
                "mast, which turn its output into radio waves; it needs "
                "precise timing. Backhaul is the link back toward the "
                "operator's core. Dell says the box has the fronthaul "
                "connectivity for up to 15 5G sectors (a sector is one "
                "antenna's slice of coverage; a typical mast has three per "
                "frequency band). Port counts and speeds are not published "
                "in the sources this twin opened."
            ),
        ),
        BoxRegion(
            id="coldplate", kind="coldplate", label="Cold plate",
            x=16, y=29, w=40, h=5,
            description=(
                "A metal plate with coolant channels inside it. Every part "
                "that makes heat is drawn against it, above or below. The "
                "coolant passing through picks the heat up and carries it "
                "to the right, toward the pump and the wall. Dell "
                "describes the cooling as closed-loop liquid cooling and "
                "has not published the plate's design; one plate serving "
                "every part is this twin's simplification."
            ),
        ),
        BoxRegion(
            id="pump", kind="pump", label="Pump",
            x=57, y=29, w=4, h=5,
            description=(
                "The pump that moves the coolant round the loop: through "
                "the cold plate, out through the wall to the exchanger, "
                "and back. The loop is closed, so the same coolant "
                "circulates for the life of the box and nothing is "
                "plumbed to the site. In this twin's model the pump is "
                "also the thermostat: it runs slowly in the cold so the "
                "electronics keep their own warmth, and flat out on a hot "
                "day. That control scheme is the twin's reading; Dell has "
                "not published one."
            ),
        ),
        BoxRegion(
            id="power-conv", kind="power", label="Power conversion",
            x=16, y=35, w=10, h=15,
            description=(
                "Converts the site's power feed to the voltages the board "
                "needs. Conversion is never perfectly efficient, and what "
                "it loses becomes heat inside the sealed box, so it is "
                "counted in the heat ledger like everything else. The "
                "XR9700's input options and power draw are not published "
                "in the sources this twin opened; a Dell statement that "
                "the design suits power-limited sites is as far as they go."
            ),
        ),
        BoxRegion(
            id="idrac", kind="management", label="iDRAC",
            x=28, y=35, w=8, h=15,
            description=(
                "The integrated Dell Remote Access Controller: a small, "
                "always-on computer that supervises the server and can be "
                "reached over the network when the main processor is off. "
                "Dell says the XR9700 carries iDRAC with zero-touch "
                "provisioning, meaning the box configures itself from the "
                "network after someone mounts it and connects it. On a "
                "pole that matters more than in a data hall, because every "
                "visit needs a truck and a climb. In this twin it also "
                "decides when the electronics are warm enough to start."
            ),
        ),
        BoxRegion(
            id="storage", kind="storage", label="NVMe",
            x=38, y=35, w=8, h=15,
            description=(
                "Flash storage for the operating system and the radio "
                "software. Flash has no moving parts, which suits a box "
                "that shakes in the wind on a pole. The XR9700's drive "
                "options are not published in the sources this twin "
                "opened."
            ),
        ),
        BoxRegion(
            id="heater", kind="heater", label="Heater",
            x=48, y=35, w=8, h=15,
            description=(
                "A heater, for the other end of the range. At -40 °C "
                "electronics that have been switched off are as cold as "
                "the air, and starting them that cold is hard on them. "
                "The Mobile Network reports that the XR9700 has an "
                "intelligent heater module alongside the liquid loop to "
                "handle both thermal extremes. How it is sequenced is not "
                "published: the preheat-then-boot order in this twin's "
                "trace, the 0 °C start threshold and the heater wattage "
                "are the twin's reading."
            ),
        ),
        BoxRegion(
            id="exchanger", kind="exchanger", label="Outer heat exchanger",
            x=62, y=6, w=10, h=50,
            description=(
                "The outside of the loop, and the only place heat leaves. "
                "Warm coolant arrives from the pump, gives its heat to the "
                "outside air across a large metal surface, and returns "
                "cooler. The coolant stays inside its tubes and the air "
                "stays outside them: heat crosses the wall, air does not. "
                "Dell has not published this exchanger's design, including "
                "whether it relies on natural convection or has its own "
                "weatherproof air movers on the outside; the twin draws a "
                "surface and takes no position. Either way, the outside "
                "air it uses never enters the enclosure."
            ),
        ),
        BoxRegion(
            id="outside-air", kind="ambient", label="Outside air and sun",
            x=76, y=6, w=22, h=50,
            description=(
                "The weather: the only heat sink this server has. A data "
                "centre server rejects heat into chilled air or facility "
                "water held at a chosen temperature. This one rejects it "
                "into whatever the day provides. Dell rates the XR9700 "
                "from -40 to 46 °C, and reports describe the rating as "
                "including direct solar radiation, which matters because "
                "sunshine on the shell is extra heat the same surface has "
                "to shed. Dust, rain and salt arrive from here too, and "
                "stop at the wall."
            ),
        ),
        BoxRegion(
            id="cable-seals", kind="seal", label="Sealed cable entries",
            x=22, y=56, w=30, h=4,
            description=(
                "Power in, fibre in and out. These sealed connectors are "
                "the only things that cross the enclosure wall besides the "
                "coolant lines to the exchanger. Each one is gasketed so "
                "that the IP66 rating holds with the cables fitted. "
                "Connector types are not published in the sources this "
                "twin opened."
            ),
        ),
        BoxRegion(
            id="pole-mount", kind="mount", label="Pole mount",
            x=2, y=4, w=6, h=56,
            description=(
                "The bracket and the pole. Dell calls the XR9700 "
                "zero-footprint: it hangs on a utility pole, a rooftop "
                "frame or a building wall and takes no floor space, with "
                "no cabinet, shelter or air conditioner beside it. A trade "
                "report gives its weight as about 18 kg and says Dell "
                "considers that suitable for one engineer to install."
            ),
        ),
    ],
    stats=[
        Stat(label="Enclosure", value="Fully enclosed, IP66, GR-3108 Class 4 (Dell)"),
        Stat(label="Cooling", value="Closed-loop liquid; no outside air through the enclosure"),
        Stat(label="Rated ambient", value="-40 to 46 °C (Dell)"),
        Stat(label="Volume and weight", value="15 litres (Dell); about 18 kg (The Mobile Network)"),
        Stat(label="Processor", value="Intel Xeon 6 SoC with vRAN Boost and AMX"),
        Stat(label="Capacity", value="Up to 15 5G sectors per server, depending on configuration (Dell)"),
        Stat(label="Management", value="iDRAC with zero-touch provisioning"),
        Stat(label="Power draw", value="Not published; the trace's watts are illustrative"),
        Stat(
            label="Status",
            value="Announced February 25, 2026; Dell said globally available 2H 2026; shipment not confirmed as of November 2026",
        ),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="StorageReview: PowerEdge XR9700, closed-loop liquid cooling meets outdoor edge compute",
            url="https://www.storagereview.com/news/poweredge-xr9700-closed-loop-liquid-cooling-meets-outdoor-edge-compute",
        ),
        SourceLink(
            label="Fierce Network: Dell debuts ruggedized outdoor server for cloud RAN and edge AI",
            url="https://www.fierce-network.com/broadband/dell-debuts-ruggedized-outdoor-server-cloud-ran-and-edge-ai",
        ),
        SourceLink(
            label="The Mobile Network: Dell takes Cloud RAN outdoors with liquid-cooled servers (heater module, about 18 kg, 10-year support)",
            url="https://the-mobile-network.com/?p=24539",
        ),
        SourceLink(
            label="ITdaily: Dell launches PowerEdge XR9700, x86 server for extreme outdoor environments",
            url="https://itdaily.com/news/datacenter/dell-poweredge-xr9700-outdoor/",
        ),
    ],
)


# The landing page's prose. It lives here, beside the anatomy overview, so
# the first paragraph a reader meets is leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="How a sealed computer on a pole gets through winter and summer",
    plain="A sealed outdoor server, from a frozen start to a hot afternoon",
    standard="What happens inside a sealed server at the cell site",
    technical="XR9700: cold start, on air, and the hot-day margin",
    expert="XR9700 thermal trace",
)

POWERON_INTRO = L(
    novice=(
        "This computer lives outdoors on a pole, sealed shut so that dust "
        "and rain cannot get in. The story below follows it through the "
        "two hardest moments of its year. It begins on a winter morning at "
        "40 below zero: power arrives, a small supervising computer wakes "
        "up alone, and a heater warms the frozen electronics before the "
        "main chip is allowed to start. Then the liquid cooling begins to "
        "circulate, the machine starts, and the phone mast it serves goes "
        "on air. The story then skips ahead to an ordinary day, and "
        "finally to the hottest afternoon the box is rated for, in full "
        "sun. Watch two things as you play. The counter for outside air "
        "passing through the box is zero on every step, because there is "
        "no opening. And the margin counter, which says how far the main "
        "chip is from its temperature limit, shrinks to almost nothing on "
        "the hot afternoon: sealing the box means the weather is the only "
        "place its heat can go."
    ),
    plain=(
        "A sealed box has two problems an indoor server never meets, and "
        "the trace visits both. It starts at -40 °C: site power arrives, "
        "the management controller wakes alone, and a heater warms the "
        "board before the processor starts. Then the pump runs, the server "
        "boots and its 5G sectors go on air. The trace then skips ahead to "
        "a mild working day and to the hottest rated afternoon, 46 °C in "
        "full sun. Outside air through the enclosure is zero on every "
        "step, and once the loop is running every watt made inside leaves "
        "through the outer heat exchanger. The price shows in the margin "
        "counter, which is smallest on the hot afternoon."
    ),
    standard=(
        "A sealed outdoor server has two problems a data hall never "
        "presents, and this trace visits both. It opens on a winter "
        "morning at -40 °C, the bottom of Dell's rated range: site power "
        "arrives, the management controller wakes alone, and a heater "
        "module warms the board before the processor is released. The "
        "pump then starts, the Xeon 6 SoC boots, and the Cloud RAN "
        "software puts up to 15 sectors on air. The trace then skips "
        "ahead, first to a mild working day with edge AI inference "
        "running beside the radio workload, then to the hottest rated "
        "afternoon, 46 °C in direct sun, which is the longest stage. Two "
        "things hold on every step: no outside air passes through the "
        "enclosure, and once the loop is running the heat rejected at the "
        "outer exchanger equals the power dissipated inside, exactly. The "
        "cost is in the margin counter: with ambient air as the only heat "
        "sink, the silicon is closest to its limit when the weather is "
        "hottest. Dell publishes the ratings; the sequence, wattages and "
        "internal temperatures are this twin's illustrative model."
    ),
    technical=(
        "Trace: off at -40 °C, standby (iDRAC only), preheat (heater on, "
        "pump off, heat soaks into mass), boot (pump at minimum, SoC up), "
        "on air (15 sectors), mild-day load, 46 °C with solar load (max "
        "dwell, minimum headroom), evening. "
        "outsideAirThroughEnclosureCfm == 0 and ventedWatts == 0 on every "
        "step; shellWatts == insideWatts whenever the pump runs. Sequence "
        "and thermal values are modeled, not published."
    ),
    expert=(
        "Cold soak, preheat, boot, on air, load, 46 °C + sun, evening. "
        "Zero outside air through the box; shell = inside once pumped; "
        "headroom minimal at rated max."
    ),
)


# --- Flow paths (future_enhancements/11, adopted under 52) -------------------
# Where the heat travels on this drawing, for the moving markers on the
# power-on page: out of the cold plate along the sealed loop, through the
# pump to the outer heat exchanger, back cooler, and from the exchanger's
# fins into outside air. The lines run along the edges of the cold plate and
# pump, clear of their labels (the drawing is stylized, and so are these
# lines). The rate is never stated here: it is the trace's ``shell_watts``,
# the heat the loop is delivering to the shell on that step, which is zero
# until the pump runs. The three lines share one label because it is one
# flow of heat: the legend gives it once and no line claims a share of it.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_PLATE, _EXCH, _AIR = _R["coldplate"], _R["exchanger"], _R["outside-air"]
_OUT_Y = _PLATE.y + _PLATE.h - 0.45
_BACK_Y = _PLATE.y + 0.45
_HEAT = dict(
    kind="coolant", label="Heat carried to the shell",
    rate_field="shell_watts", unit="W",
)

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(id="loop-out", **_HEAT, points=[(_PLATE.x + 2, _OUT_Y), (_EXCH.x + 2, _OUT_Y)]),
    FlowPath(id="loop-back", **_HEAT, points=[(_EXCH.x + 2, _BACK_Y), (_PLATE.x + 2, _BACK_Y)]),
    FlowPath(
        id="shell-to-air", **_HEAT,
        points=[(_EXCH.x + _EXCH.w - 1, _OUT_Y), (_AIR.x + 4, _OUT_Y)],
    ),
]})
