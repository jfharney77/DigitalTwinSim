"""Rack-map data: eight PowerSwitch SN6600-LD on one coolant loop, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized (project scope guardrail: a correct mental model over a mechanical
drawing).

Top to bottom the map reads as the two things a fanless, supply-less switch
has to be given:

* the **48 V busbar** across the top, with rack management small beside it:
  the SN6600-LD has no power supplies, so power arrives on a bar;
* **eight switches**, each running from the **supply manifold** on the left
  to the **return manifold** on the right: the SN6600-LD has no fan units,
  so heat leaves through a pair of couplers;
* the **plant** under them: the coolant distribution unit and the facility
  water it rejects heat into;
* and along the bottom, **one switch opened up**: the OSFP cages, the
  Spectrum-6 and the management board, all sitting on one cold-plate
  circuit that ends at the coupler pair.

The geometry lessons, all pinned by tests: there is no fan or air region to
draw; every switch reaches both manifolds; every heat-producing part of the
opened switch sits on the cold-plate circuit, and ``on_cold_plate`` (below)
is the same geometric test the engine's heat ledger routes watts by; the
plate reaches the couplers; power is on top and the plant is underneath.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, RackAnatomy, RackRegion, SourceLink, Stat

SWITCHES_PER_RACK = 8
#: Region kinds that turn electricity into heat inside the opened switch.
HEAT_KINDS = {"optics", "asic", "cpu"}
#: How far below a part a plate may start and still be "under" it (map units).
PLATE_GAP = 3.0

RACK_ILLO = Photo(
    url="/sn6600-loop.svg",
    caption=(
        "The switch on the coolant loop, schematically: cold coolant in "
        "through one coupler, across the optics cages, the ASIC and the "
        "management board, and out warm through the other. No fan is drawn "
        "because the switch has none."
    ),
    credit="Schematic illustration by this project — not a Dell or NVIDIA product image",
)

_SWITCH_DESC = (
    "One PowerSwitch SN6600-LD: 2RU, one NVIDIA Spectrum-6 at 102.4 Tb/s, 64 "
    "OSFP cages carrying 128 ports of 800 Gb/s. It has no fan units and no "
    "power supplies. It slides in until two UQD8 couplers at the back mate "
    "with the rack manifolds, one cold and one hot, and a clip lands on the "
    "48 V busbar. NVIDIA lists 5.7 litres per minute of coolant per switch "
    "and a typical 3.3 kW draw with fully retimed optics. Eight of these is "
    "819.2 Tb/s, the 'more than 800 Tb/s' Dell quotes for a PowerRack for "
    "networking."
)


def _switch(i: int) -> RackRegion:
    return RackRegion(
        id=f"sw-{i}", kind="switch", label=f"SN6600-LD {i} · 102.4 Tb/s",
        x=11, y=11 + 5 * (i - 1), w=78, h=4, description=_SWITCH_DESC,
    )


ANATOMY = RackAnatomy(
    id="sn6600-ld",
    name="PowerSwitch SN6600-LD · eight switches on one coolant loop",
    vendor="Dell Technologies (NVIDIA Spectrum-6)",
    form_factor="2RU fully liquid-cooled switch, 48 V busbar; eight per PowerRack for networking",
    generation="Spectrum-6, 102.4 Tb/s · PowerRack for networking announced May 2026, stated availability September 2026",
    year=2026,
    width=100,
    height=80,
    overview=L(
        novice=(
            "A network switch is the box that passes data between computers. "
            "This one, the Dell PowerSwitch SN6600-LD, is built for data "
            "centers full of AI hardware, and it is unusual in two ways: it "
            "has no fans and no power supplies of its own. A switch this "
            "fast turns about 3,300 watts into heat, as much as two "
            "household kettles, in a box two rack units tall (about nine "
            "centimetres). Instead of blowing air through it, the rack pumps "
            "a water and antifreeze mix through metal plates pressed against "
            "the hot parts, the same way the newest AI servers are cooled. "
            "The map shows a rack of eight of these switches. Blue pipes on "
            "the left bring cold liquid, pipes on the right take warm liquid "
            "away, and a bar across the top brings electricity. Because "
            "there is no fan to fall back on, the order of starting up "
            "changes: the liquid has to be flowing before anyone turns the "
            "power on, and only then can the network connections come up."
        ),
        plain=(
            "The SN6600-LD is a 2RU Ethernet switch on NVIDIA's Spectrum-6 "
            "chip: 102.4 Tb/s across 64 cages, 128 ports of 800 Gb/s. NVIDIA "
            "calls it fully liquid-cooled, and its manual lists no fan units "
            "and no power supplies. Heat leaves through two quick-disconnect "
            "couplers into the rack's coolant loop, and power arrives on a "
            "48 V busbar. Dell's PowerRack for networking puts eight in one "
            "rack for a little over 800 Tb/s. The map draws that rack as a "
            "coolant circuit: supply manifold on the left, return on the "
            "right, the eight switches between them, the pump unit and "
            "building water below, and one switch opened along the bottom. "
            "The lesson is the order. The loop is filled and checked before "
            "the busbar goes live, and links come up last."
        ),
        standard=(
            "The PowerSwitch SN6600-LD is Dell's name for NVIDIA's "
            "liquid-cooled Spectrum-6 switch: 2RU, 102.4 Tb/s, 64 OSFP cages "
            "carrying 128 ports of 800 Gb/s, fed from a 40 to 60 V DC "
            "busbar. NVIDIA describes it as fully liquid-cooled and lists no "
            "fan units and no power supply units for it; the air-cooled "
            "SN6600 with the same ASIC is 3RU with five fans and four "
            "supplies. So the switch joins the coolant loop the way a GPU "
            "tray does. It takes 5.7 litres per minute of PG25 (a 25% "
            "propylene glycol mix) through one cold and one hot UQD8 "
            "coupler, and NVIDIA's manual says to flood the cooling system "
            "before powering on. Dell's PowerRack for networking carries "
            "eight per rack, 819.2 Tb/s by multiplication, announced in May "
            "2026 for availability that September. The map draws the rack "
            "as a circuit: busbar on top, manifolds left and right, plant "
            "below, one switch opened along the bottom. The trace is the "
            "order that follows: coolant, then power, then links."
        ),
        technical=(
            "SN6600-LD: Spectrum-6, 102.4 Tb/s, 64 x OSFP (riding heat "
            "sink cages), 128 x 800G, 2RU, 33 kg, 19-inch MGX v1.2 rack, "
            "48 VDC busbar (40-60 V), typical 3.3 kW with fully retimed "
            "optics, 2.79 kW with transmit-retimed. PSUs and fan units: N/A "
            "(NVIDIA). Liquid: PG25, UQD8 v2, 1 cold + 1 hot, 5.7 lpm, "
            "16.5 psi drop, 340 ml, supply 17-45 C. Rack of 8: 819.2 Tb/s, "
            "45.6 lpm, 26.4 kW, about 8.7 C rise at assumed PG25 "
            "properties. Asserted: liquid watts = IT watts on every step, "
            "air watts = 0 by the plate geometry, flow before the first "
            "watt, links only after verified flow, fill and purge holds max "
            "dwell. Component watt split and plate layout are unpublished "
            "and illustrative."
        ),
        expert=(
            "Spectrum-6 102.4T, 2RU, fanless, PSU-less: UQD8 x2, 5.7 lpm "
            "PG25, 48 V busbar, 3.3 kW typ. x8 per PowerRack: 819.2 Tb/s, "
            "45.6 lpm, 26.4 kW to liquid. Flood before power."
        ),
    ),
    regions=[
        RackRegion(
            id="busbar", kind="power", label="48 V DC busbar and power shelves",
            x=4, y=2, w=68, h=6,
            description=(
                "The rack's power. The SN6600-LD has no power supply units; "
                "NVIDIA lists a 40 to 60 V DC busbar input, nominally 48 V. "
                "Shelves in the rack convert the building's AC once and feed "
                "a bar down the back, and each switch clips onto it as it is "
                "seated. Moving the conversion out of the switch is half of "
                "why the liquid-cooled body is 2RU where the air-cooled "
                "SN6600, with four supplies and five fans in the chassis, is "
                "3RU. Dell has not published the shelf count or rating for "
                "the networking rack."
            ),
        ),
        RackRegion(
            id="rack-controller", kind="management", label="Rack controller",
            x=76, y=2, w=20, h=6,
            description=(
                "Rack-level management. Dell says its networking racks are "
                "managed alongside compute racks through the Dell Integrated "
                "Rack Controller. Each switch also has its own BMC "
                "(baseboard management controller) on an RJ45 port. In this "
                "twin the controller's job is the interlock: it is the place "
                "where 'flow verified' is known before the busbar is "
                "energized. Dell has not published how its controller "
                "sequences a networking rack; the hold drawn here is the "
                "twin's reading of NVIDIA's flood-before-power instruction."
            ),
        ),
        RackRegion(
            id="manifold-supply", kind="manifold", label="Supply manifold · cold",
            x=4, y=11, w=5, h=39,
            description=(
                "The cold side of the rack loop. Coolant from the CDU rises "
                "in this manifold and one blind-mate UQD8 port per switch "
                "position hands it to that switch. NVIDIA allows a supply "
                "temperature from 17 to 45 degrees C, so the loop can run on "
                "warm water without chillers. Blind-mate means there are no "
                "hoses to attach: pushing the switch home makes the "
                "connection."
            ),
        ),
        *[_switch(i) for i in range(1, SWITCHES_PER_RACK + 1)],
        RackRegion(
            id="manifold-return", kind="manifold", label="Return manifold · warm",
            x=91, y=11, w=5, h=39,
            description=(
                "The warm side. Each switch's hot coupler empties into this "
                "manifold, which carries the rack's heat back to the CDU. At "
                "the published flow and typical power the return runs about "
                "9 degrees C warmer than the supply. The eight switches are "
                "in parallel between the two manifolds, which is why "
                "NVIDIA's flow figure multiplies by the number of switches "
                "and its pressure drop does not."
            ),
        ),
        RackRegion(
            id="cdu", kind="cdu", label="Coolant distribution unit",
            x=4, y=53, w=40, h=7,
            description=(
                "The CDU (coolant distribution unit): pumps, a plate heat "
                "exchanger and a gas-release valve. It circulates the rack's "
                "PG25 and passes its heat to facility water without the two "
                "liquids mixing. It also fills the loop. The switches ship "
                "holding nitrogen, and the CDU's fill pushes coolant in "
                "while the valve lets the gas out. Whether a networking "
                "PowerRack carries its own CDU or shares a row unit is not "
                "published; Dell's PowerCool CDU C7000 (4U, more than "
                "220 kW) is the unit it announced alongside."
            ),
        ),
        RackRegion(
            id="facility", kind="facility", label="Facility water",
            x=48, y=53, w=48, h=7,
            description=(
                "The building's water loop, where the heat finally goes. A "
                "rack of eight switches hands it about 26 kW, small beside "
                "a GPU rack's 100 kW or more, but it is the same water and "
                "the same plumbing, which is the point of a liquid-cooled "
                "switch: the network row stops needing a separate air "
                "system."
            ),
        ),
        RackRegion(
            id="cages", kind="optics", label="64 OSFP cages · 128 × 800G",
            x=4, y=64, w=32, h=8,
            description=(
                "The front panel: 64 OSFP cages, each two ports of 800 Gb/s "
                "on 200G-class lanes. NVIDIA calls the liquid-cooled cages "
                "RHS type (riding heat sink): the sink that presses on each "
                "plugged module belongs to the cage, and here it is on the "
                "coolant circuit. The air-cooled SN6600 uses IHS type, "
                "where each module carries its own finned sink for the fans "
                "to blow through. Optics are a large share of the heat: the "
                "510 W gap between NVIDIA's two typical-power figures is "
                "entirely the choice of module."
            ),
        ),
        RackRegion(
            id="asic", kind="asic", label="Spectrum-6 · 102.4 Tb/s",
            x=38, y=64, w=22, h=8,
            description=(
                "NVIDIA Spectrum-6, the switching chip: 102.4 Tb/s on one "
                "ASIC with 200G-class SerDes, twice the Spectrum-4 it "
                "follows. It is the densest heat source in the box and sits "
                "under the main cold plate. The same chip in the air-cooled "
                "SN6600 needs a 3RU chassis and five fans."
            ),
        ),
        RackRegion(
            id="mgmt-board", kind="cpu", label="CPU + BMC",
            x=62, y=64, w=14, h=8,
            description=(
                "The management board: an 8-core x86 processor with 32 GB "
                "of DDR5 and an 80 GB NVMe SSD that runs the network "
                "operating system, plus the BMC. It is the first thing to "
                "wake when the busbar goes live and the smallest heat "
                "source in the switch. With no fan in the chassis it has to "
                "be on the coolant circuit too, or have no path for its "
                "heat at all; the twin draws it on the plate."
            ),
        ),
        RackRegion(
            id="coldplate", kind="coldplate", label="Cold-plate circuit · PG25 · 340 ml",
            x=4, y=73, w=72, h=4,
            description=(
                "The coolant path inside one switch, drawn as a single "
                "strip under every heat source. NVIDIA publishes its "
                "outside: 340 ml of liquid, 5.7 litres per minute, a "
                "16.5 psi pressure drop, 5 bar working pressure. It does "
                "not publish the inside, so how the plates are arranged "
                "and in what order the coolant meets them is the twin's "
                "drawing. From the factory this circuit is full of "
                "nitrogen at slight pressure, which is how a leak in "
                "shipping shows up before any liquid is involved."
            ),
        ),
        RackRegion(
            id="uqd", kind="coupling", label="UQD8 pair",
            x=79, y=64, w=17, h=13,
            description=(
                "The two couplers at the back of the switch, one cold and "
                "one hot. UQD (universal quick disconnect) is an Open "
                "Compute Project coupling that seals itself when pulled "
                "apart; 8 is the size, and NVIDIA specifies version 2. "
                "They are blind-mate: there is no hose, and the switch "
                "connects to the manifolds by being pushed into the rack. "
                "This pair is the only way heat leaves the switch."
            ),
        ),
    ],
    stats=[
        Stat(label="Switching capacity", value="102.4 Tb/s per switch (NVIDIA Spectrum-6); 8 per rack = 819.2 Tb/s"),
        Stat(label="Ports", value="64 OSFP cages, 128 × 800 Gb/s (also described as 64 × 1.6 Tb/s)"),
        Stat(label="Form factor", value="2RU, 33 kg, 19-inch MGX v1.2 rack (air-cooled SN6600: 3RU, 52 kg)"),
        Stat(label="Cooling", value="Fully liquid-cooled (NVIDIA); fan units: N/A (air-cooled SN6600: 5)"),
        Stat(label="Coolant", value="PG25, 5.7 l/min per switch, UQD8 v2 (1 cold + 1 hot), supply 17–45 °C"),
        Stat(label="Power", value="48 V DC busbar (40–60 V); typical 3.3 kW with fully retimed optics, 2.79 kW with transmit-retimed"),
        Stat(label="Rack of eight", value="45.6 l/min, 26.4 kW typical, about 8.7 °C coolant rise (twin's arithmetic)"),
        Stat(label="Status", value="PowerRack for networking announced May 2026; stated availability September 2026 (not confirmed shipping here)"),
    ],
    photo=RACK_ILLO,
    sources=[
        SourceLink(
            label="NVIDIA Spectrum-6 SN6000 hardware user manual — Introduction (SN6600-LD: fully liquid-cooled, RHS cages, busbar; PSUs and fan units N/A)",
            url="https://networking-docs.nvidia.com/sn6000hw/introduction",
        ),
        SourceLink(
            label="NVIDIA SN6000 hardware user manual — Specifications (size, weight, typical power, 48 VDC, MGX rack)",
            url="https://networking-docs.nvidia.com/sn6000hw/specifications",
        ),
        SourceLink(
            label="NVIDIA SN6000 hardware user manual — Liquid cooling specifications (PG25, UQD8 v2, 5.7 lpm, 16.5 psi, 340 ml, 17–45 °C)",
            url="https://networking-docs.nvidia.com/sn6000hw/liquid-cooling-specifications",
        ),
        SourceLink(
            label="NVIDIA SN6000 hardware user manual — Liquid-cooled systems deployment (nitrogen fill, flood before power, leak check)",
            url="https://networking-docs.nvidia.com/sn6000hw/liquid-cooled-systems-deployment",
        ),
        SourceLink(
            label="Dell blog — Dell PowerRack transforms AI infrastructure with scalable compute, networking and storage",
            url="https://www.dell.com/en-us/blog/dell-powerrack-transforms-ai-infrastructure-with-scalable-compute-networking-storage/",
        ),
        SourceLink(
            label="Techzine — Dell announces AI Factory expansions at Dell Technologies World (May 18, 2026: eight SN6600 per rack, 800 Tb/s, September 2026)",
            url="https://www.techzine.eu/news/infrastructure/141423/dell-announces-ai-factory-expansions-at-dell-technologies-world/",
        ),
        SourceLink(
            label="CoreWeave — Liquid-cooled switching doubles AI network bandwidth per rack (SN6600-LD deployment, 16 per 48U rack)",
            url="https://coreweave.com/blog/liquid-cooled-switching-doubles-ai-network-bandwidth-per-rack",
        ),
        SourceLink(
            label="Net Solution Works (Dell reseller) — PowerSwitch SN6600-LD listing (2U, 64 × OSFP224, 102.4 Tbps)",
            url="https://www.netsolutionworks.com/powerswitch-sn6600-ld.asp",
        ),
    ],
)


def on_cold_plate(region_id: str) -> bool:
    """True when a cold-plate region lies directly under ``region_id`` and
    spans its width. This is the geometric fact the engine's heat ledger
    routes watts by: a part on a plate gives its heat to liquid, a part with
    nothing under it gives its heat to air."""
    by_id = {r.id: r for r in ANATOMY.regions}
    part = by_id[region_id]
    for plate in ANATOMY.regions:
        if plate.kind != "coldplate":
            continue
        gap = plate.y - (part.y + part.h)
        spans = plate.x <= part.x and part.x + part.w <= plate.x + plate.w
        if 0 <= gap <= PLATE_GAP and spans:
            return True
    return False


# The trace page's landing prose, leveled like everything else.
INTRO_TITLE = L(
    novice="A network switch with no fans, and why the water goes on first",
    plain="A fanless switch: coolant first, power second, links last",
    standard="The switch joins the coolant loop",
    technical="SN6600-LD: flood, verify, power, train",
    expert="Fanless Spectrum-6 x8: flow before links",
)

INTRO = L(
    novice=(
        "Watch a rack of eight network switches being started. These "
        "switches have no fans. All their heat is carried away by liquid "
        "pumped through them, so the first half of the sequence has nothing "
        "to do with networking: the switches are pushed into place, the "
        "pipes are filled, the gas they were shipped with is let out, and "
        "every joint is checked for leaks. Only then is the power turned on, "
        "and only after that do the network connections come up. The "
        "counters on the right keep two sums. One adds up the electricity "
        "the switches use. The other adds up the heat the liquid carries "
        "away. They are always equal, and the heat going into the room's "
        "air stays at zero."
    ),
    plain=(
        "The trace starts a rack of eight SN6600-LD switches. The first "
        "four steps are plumbing: seat the switches, flood the loop and "
        "vent the nitrogen, check flow and leaks. Then the 48 V busbar goes "
        "live, the network OS boots, 1,024 ports train, and the rack "
        "carries traffic. The counters keep a heat ledger: liquid watts "
        "equal the switches' electrical watts on every step, and air watts "
        "stay at zero because every heat source sits on a cold plate and "
        "there are no fans."
    ),
    standard=(
        "The trace brings up a rack of eight SN6600-LD switches, and the "
        "order is the lesson. First the plumbing: the switches are seated "
        "and blind-mate to the manifolds, the CDU floods the loop and vents "
        "the factory nitrogen, and flow and leak-tightness are verified on "
        "every switch. Then the electricity: the 48 V busbar goes live, the "
        "network OS programs the Spectrum-6, the optics power up and 1,024 "
        "ports train. Every step carries a heat ledger. The switches' "
        "electrical watts all leave as liquid watts, the air term is zero "
        "by where the parts sit, and the fan count is eight times NVIDIA's "
        "listed number, which is none. No link comes up before flow is "
        "verified."
    ),
    technical=(
        "Steps 0-3: seat (UQD8 blind-mate), flood and purge N2 (max dwell), "
        "verify 8 x 5.7 = 45.6 lpm and leak-check. Steps 4-8: 48 V busbar, "
        "NOS, link training (8 x 128 ports), line rate. Ledger per step: "
        "liquidWatts = itWatts, airWatts = 0 by plate geometry, "
        "fansInRack = 8 x 0. dT = Q / (m_dot x cp). linksUp > 0 only after "
        "verify."
    ),
    expert=(
        "Seat, flood, verify, then 48 V, NOS, train. Liquid = IT watts; "
        "air = 0; fans = 0."
    ),
)


# --- Flow paths (future_enhancements/11, adopted under 52) -------------------
# Where the coolant travels on this drawing, for the moving markers on the
# bring-up page. The geometry follows the regions above (the drawing is
# stylized, and so are these lines); the rate is never stated here: it is the
# trace's ``flow_lpm``. Every line shares one label because it is one loop:
# the legend gives the rack's flow once and no line claims a share of it.
# A branch runs along the lower edge of its switch, clear of the label.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_SUPPLY_X = _R["manifold-supply"].x + _R["manifold-supply"].w / 2
_RETURN_X = _R["manifold-return"].x + _R["manifold-return"].w / 2
_MANIFOLD_FOOT = _R["manifold-supply"].y + _R["manifold-supply"].h - 2
_CDU_Y = _R["cdu"].y + 1.5
_GAP_Y = (_R["manifold-return"].y + _R["manifold-return"].h + _R["cdu"].y) / 2
_CDU_IN_X = _R["cdu"].x + _R["cdu"].w - 6
_LOOP = dict(kind="coolant", label="Rack coolant loop", rate_field="flow_lpm", unit="L/min")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(id="supply", **_LOOP, points=[(_SUPPLY_X, _CDU_Y), (_SUPPLY_X, _MANIFOLD_FOOT)]),
    *[
        FlowPath(
            id=f"branch-{r.id}", **_LOOP,
            points=[
                (_R["manifold-supply"].x + _R["manifold-supply"].w, r.y + r.h),
                (_R["manifold-return"].x, r.y + r.h),
            ],
        )
        for r in ANATOMY.regions if r.kind == "switch"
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
