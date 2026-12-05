"""Rack-as-loop anatomy data: an IR7000 with PowerCool cooling, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over exact rack units (project
scope guardrail).

The view is a front elevation of the rack drawn as a cooling system: four
generic IT bays (the heat source — whatever dense payload the site racks)
between a supply manifold on the left and a return manifold on the right,
the enclosed rear-door heat exchanger drawn as the far-right strip, and the
plant row along the bottom — CDU, facility water connection, and the
leak/flow instrumentation. The power shelf across the top feeds the load
whose heat the loop exists to remove.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, RackAnatomy, RackRegion, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
LOOP_ILLO = Photo(
    url="/ir7000-loop.svg",
    caption=(
        "The IR7000 as a cooling loop, schematically: the CDU pumps treated "
        "coolant up the supply manifold, through cold plates in every IT "
        "bay, and back down the return; the rear-door heat exchanger "
        "catches the air-side remainder; and all of it leaves as warm "
        "facility water."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)


_BAY_DESC = L(
    standard=(
        "An IT bay — the loop's heat source. Whatever dense payload the site "
        "racks here (GB200 NVL72 trays, dense M7725 CPU sleds), "
        "its processors sit under cold plates: "
        + term("cold plate", "machined copper blocks with coolant channels, clamped where a heatsink would go")
        + ". Each bay taps "
        "the manifolds through blind-mate quick disconnects — dry-break "
        "fittings that seal both halves the instant a sled is pulled — so "
        "service never means draining the loop. To the cooling system a bay is "
        "simply a resistance that turns electricity into hot coolant."
    ),
    novice=(
        "An IT bay, one of the spaces where the computers go. For the "
        "loop it is where the heat comes from. Whatever dense "
        "equipment the site installs here (GB200 NVL72 trays, dense "
        "M7725 CPU sleds), its processors sit under cold plates. A "
        "cold plate is a copper block with channels for coolant "
        "machined into it, clamped on where a heatsink would normally "
        "go. The bay joins the rack's two main pipes, the manifolds, "
        "through blind-mate quick disconnects. These couplings connect "
        "as a sled slides in, and both halves seal the instant a sled "
        "is pulled out, so servicing never means draining the loop. As "
        "far as the cooling system is concerned, a bay is simply "
        "something that takes in electricity and gives out hot coolant."
    ),
    expert=(
        "IT bay, the heat source. Payload processors (GB200 NVL72 "
        "trays, M7725 CPU sleds) sit under copper cold plates and tap "
        "the manifolds through blind-mate dry-break QDs, so service "
        "never drains the loop. To the loop a bay is a resistance "
        "turning electricity into hot coolant."
    ),
)


def _bay(idx: int, y0: float) -> RackRegion:
    b = f"b{idx}"
    return RackRegion(
        id=f"coldplate-{b}", kind="coldplate", label=f"IT bay {idx} · cold plates",
        x=14, y=y0, w=60, h=14, description=_BAY_DESC,
    )


ANATOMY = RackAnatomy(
    id="ir7000",
    name="Integrated Rack 7000 + PowerCool loop",
    vendor="Dell Technologies",
    form_factor="ORv3 21-inch rack · in-rack CDU · rear-door heat exchanger",
    generation="Dell IR7000 / PowerCool (OCP 2024)",
    year=2024,
    width=100,
    height=84,
    overview=L(
        novice=(
            "Nothing in this twin boots. The subject is not a computer but the "
            "plumbing that keeps computers cool — and at the power levels "
            "modern AI hardware reaches, moving air over it is no longer "
            "enough, so the heat is carried away by liquid instead. The diagram "
            "is the rack drawn as a loop: cool liquid goes up one side, passes "
            "over metal plates pressed against the hot chips, comes back warmer "
            "down the other side, and gives its heat to the building's water "
            "supply. The single most important idea here is that heat does not "
            "disappear. Every watt of electricity that goes into the equipment "
            "comes back out as heat that has to go somewhere, and the whole "
            "design is an argument about where. Watch the two heat figures: "
            "added together, they always equal exactly what the equipment is "
            "drawing."
        ),
        plain=(
            "The Integrated Rack 7000 with PowerCool liquid cooling, at 33 to "
            "264 kW per rack. The subject is a thermal system rather than a "
            "computer, so nothing boots: the map is the rack drawn as a cooling "
            "loop — coolant distribution unit, supply and return manifolds, "
            "cold plates over four generic IT bays, an enclosed rear-door heat "
            "exchanger, facility water, and leak and flow sensors — and the "
            "trace is commissioning and thermal ramp. The governing idea is "
            "conservation: the liquid and air heat figures always sum exactly "
            "to the IT load, because heat does not vanish. Flow is established "
            "before any heat arrives."
        ),
        standard=(
            "The Integrated Rack 7000 is Dell's Open Compute ORv3-based rack "
            "for extreme-density AI and HPC — 33 to 264 kW per rack today, with "
            "a roadmap toward 480 kW — and PowerCool is the liquid-cooling "
            "family that makes such density survivable. This twin draws the "
            "rack as what it thermally is: a closed coolant loop. An in-rack "
            "coolant distribution unit (CDU) pumps treated coolant up a supply "
            "manifold, through cold plates on every processor in every IT bay, "
            "and back down a return manifold to a heat exchanger that hands the "
            "heat to facility water; an enclosed rear-door heat exchanger "
            "(eRDHx) catches the ten-or-so percent that still leaves by air, "
            "making the rack room-neutral. Heat is conserved: every watt the "
            "payload draws through the power shelf leaves through one of those "
            "two paths, and the trace on the first page shows the books "
            "balancing at every step. The layout is a stylized mental model, "
            "not a rack-accurate drawing."
        ),
        technical=(
            "IR7000 with PowerCool, 33–264 kW/rack, roadmap to 480 kW. A "
            "thermal system, not a compute one — the anatomy is the loop: RCDU, "
            "supply/return manifolds, cold plates over four generic bays, "
            "eRDHx, facility water, instrumentation. Phase order fill → pump → "
            "verify → airdoor → load → balance → steady. Asserted with no "
            "tolerance: `liquidWatts + airWatts == itLoadWatts` on every step; "
            "liquid share ≥85% under load; flow strictly precedes the first "
            "watt and is monotonic; per-branch leak and flow verification holds "
            "max dwell. Bays are drawn generic because to the loop any payload "
            "is heat."
        ),
        expert=(
            "Thermal loop, 33–264 kW/rack. `liquidWatts + airWatts == "
            "itLoadWatts` asserted exactly, no tolerance — the twin's reason "
            "for existing. Liquid share ≥85% under load; flow strictly precedes "
            "heat and is monotonic; leak/flow verification holds max dwell. "
            "Payload drawn generic: to the loop it is heat."
        ),
    ),
    regions=[
        RackRegion(
            id="power-shelf", kind="power", label="Power shelf → busbar",
            x=2, y=1, w=92, h=6,
            description=L(
                standard=(
                    "The ORv3 power shelf and DC busbar feeding the IT bays — "
                    "the same centralized-rectification design the XE9712 twin "
                    "describes. In this twin it matters as the *input* side of "
                    "the energy balance: the wattage flowing through this "
                    "busbar is exactly the heat the loop below must remove. "
                    "Cooling capacity and power capacity are two views of one "
                    "number, which is why Dell sizes IR7000 power and PowerCool "
                    "cooling as a matched pair."
                ),
                novice=(
                    "The power shelf turns the building's electricity into the DC "
                    "the equipment uses, and the busbar, a power rail, carries it "
                    "to the IT bays. The XE9712 twin describes the same design, "
                    "where the conversion is done centrally for the whole rack. In "
                    "this twin it matters for one reason. It is the way in for "
                    "energy. The wattage passing through this busbar is exactly "
                    "the heat that the loop below has to carry away. How much "
                    "power a rack can supply and how much heat it can remove are "
                    "one figure looked at from two sides, and that is why Dell "
                    "sizes the IR7000's power and the PowerCool cooling together."
                ),
                expert=(
                    "ORv3 shelf and DC busbar, centralized rectification as in the "
                    "XE9712 twin. Here it is the input side of the energy balance: "
                    "busbar watts are exactly the heat the loop must remove, which "
                    "is why IR7000 power and PowerCool cooling are sized as a pair."
                ),
            ),
        ),
        _bay(1, 9),
        _bay(2, 25),
        _bay(3, 41),
        _bay(4, 57),
        RackRegion(
            id="manifold-supply", kind="manifold", label="Supply",
            x=2, y=9, w=9, h=62,
            description=L(
                standard=(
                    "The vertical supply manifold: cool coolant from the CDU "
                    "rises here and branches into every IT bay through "
                    "blind-mate quick disconnects. Manifolds are sized "
                    "generously — hundreds of liters per minute at full load — "
                    "because pressure drop is pump energy, and pump energy is "
                    "overhead the facility pays forever."
                ),
                novice=(
                    "The supply manifold is a pipe that runs up the side of the "
                    "rack. Cool coolant from the CDU, the pump unit at the bottom, "
                    "rises through it and branches off into every IT bay through "
                    "couplings that connect by themselves when equipment is slid "
                    "in. The pipe is made wide enough for hundreds of litres a "
                    "minute when the rack is fully loaded. A narrow pipe would "
                    "resist the flow, the pumps would have to work harder to push "
                    "through it, and their electricity is a cost the site pays for "
                    "as long as the rack runs."
                ),
                expert=(
                    "Vertical supply: cool coolant rises from the CDU and branches "
                    "to each bay through blind-mate QDs. Sized for hundreds of "
                    "litres a minute at full load, because pressure drop is pump "
                    "energy."
                ),
            ),
        ),
        RackRegion(
            id="manifold-return", kind="manifold", label="Return",
            x=77, y=9, w=9, h=62,
            description=L(
                standard=(
                    "The vertical return manifold: coolant leaves each bay a "
                    "few degrees warmer and collects here on its way back to "
                    "the CDU's heat exchanger. The supply-to-return temperature "
                    "rise is the loop's most honest gauge — flow times "
                    "temperature rise *is* the heat being carried, and the CDU "
                    "modulates its pumps to hold that rise steady as load "
                    "changes."
                ),
                novice=(
                    "The return manifold is the pipe on the other side of the "
                    "rack. Coolant comes out of each bay a few degrees warmer than "
                    "it went in and gathers here on its way back to the heat "
                    "exchanger in the CDU. The difference in temperature between "
                    "the supply side and the return side is the most honest "
                    "reading the loop has. The amount of coolant flowing, "
                    "multiplied by how much it warmed up, is the heat being "
                    "carried. The CDU speeds its pumps up and slows them down to "
                    "keep that warming steady as the computers' load changes."
                ),
                expert=(
                    "Vertical return: coolant leaves each bay a few degrees warmer "
                    "and collects for the CDU exchanger. Flow times temperature "
                    "rise is the heat carried; the CDU modulates pump speed to "
                    "hold the rise steady across load."
                ),
            ),
        ),
        RackRegion(
            id="door", kind="airdoor", label="eRDHx",
            x=88, y=9, w=10, h=62,
            description=L(
                standard=(
                    "The enclosed rear-door heat exchanger (eRDHx): "
                    + term("eRDHx", "a water coil and fan wall built into the rack's rear door")
                    + ". "
                    "Components without cold plates — DIMMs, NICs, drives, the "
                    "power shelves — still heat the air inside the rack; the "
                    "door captures that exhaust heat and returns it to the "
                    "liquid loop instead of the room. Dell quotes up to 60% "
                    "cooling-energy savings compared with standard solutions, "
                    "and the practical effect is that a 264 kW rack is "
                    "room-neutral: the aisle behind it stays office-warm."
                ),
                novice=(
                    "The enclosed rear-door heat exchanger, eRDHx for short, is a "
                    "coil of water pipes and a wall of fans built into the back "
                    "door of the rack. Some parts have no cold plate: memory "
                    "modules, network cards, drives and the power shelves. They "
                    "still warm the air inside the rack. The door takes the heat "
                    "out of that air as it leaves and passes it to the liquid "
                    "loop, so it does not go into the room. Dell quotes up to 60% "
                    "savings in cooling energy compared with standard solutions. "
                    "In practice it means a 264 kW rack adds no heat to the room, "
                    "and the aisle behind it stays about as warm as an office."
                ),
                expert=(
                    "eRDHx: water coil and fan wall in the rear door. Captures "
                    "exhaust heat from unplated parts (DIMMs, NICs, drives, power "
                    "shelves) and returns it to the liquid loop. Dell quotes up to "
                    "60% cooling-energy savings against standard solutions; a 264 "
                    "kW rack is room-neutral."
                ),
            ),
        ),
        RackRegion(
            id="cdu", kind="cdu", label="PowerCool CDU — pumps + heat exchanger",
            x=2, y=75, w=44, h=8,
            description=L(
                standard=(
                    "The in-rack coolant distribution unit, Dell's PowerCool "
                    "RCDU family: redundant pumps, a plate heat exchanger, and "
                    "the loop's control brain. It keeps the rack loop and the "
                    "facility water hydraulically separate — they exchange heat "
                    "through the plate exchanger but never mix, so a facility "
                    "water-quality problem cannot corrode a cold plate. Dell "
                    "rates the RCDU at up to 160 kW per unit; extreme racks pair units "
                    "or step up to row-scale CDUs."
                ),
                novice=(
                    "The coolant distribution unit, or CDU, built into the rack. "
                    "This one is from Dell's PowerCool RCDU family. It holds the "
                    "pumps, in a redundant set so that one can fail without "
                    "stopping the flow, a plate heat exchanger, and the controls "
                    "that run the loop. It keeps the rack's coolant and the "
                    "building's water apart. Heat passes between them through the "
                    "plates of the exchanger, and the two liquids never mix, so "
                    "poor-quality building water cannot corrode a cold plate. Dell "
                    "rates the RCDU at up to 160 kW per unit. Racks that need more "
                    "use two units, or move up to a CDU that serves a whole row."
                ),
                expert=(
                    "PowerCool RCDU: redundant pumps, plate heat exchanger, loop "
                    "control. Rack loop and facility water are hydraulically "
                    "separate, exchanging heat without mixing, so facility water "
                    "quality cannot reach a cold plate. Rated to 160 kW per unit; "
                    "beyond that, paired units or row-scale CDUs."
                ),
            ),
        ),
        RackRegion(
            id="facility", kind="facility", label="Facility water",
            x=48, y=75, w=28, h=8,
            description=L(
                standard=(
                    "The facility water connection — where every watt "
                    "ultimately goes. Warm water leaving here is the rack's "
                    "true output, and modern sites treat it as a resource: at "
                    "the elevated temperatures direct liquid cooling allows, "
                    "the return loop can feed heat-reuse systems or dry "
                    "coolers that spend a fraction of a chiller's energy. The "
                    "twin ends the story here on purpose: the heat does not "
                    "disappear, it just becomes someone else's warm water."
                ),
                novice=(
                    "The connection to the building's water, and the place every "
                    "watt ends up. The warm water leaving here is what the rack "
                    "really produces, and modern sites treat it as something of "
                    "value. Direct liquid cooling can run at raised temperatures, "
                    "so the returning water is warm enough to feed systems that "
                    "reuse the heat, or to go to dry coolers, which use a fraction "
                    "of the energy of a chiller. The twin's story stops here on "
                    "purpose. The heat does not disappear. It becomes someone "
                    "else's warm water."
                ),
                expert=(
                    "Facility water connection, the final sink. At DLC return "
                    "temperatures the warm water can feed heat reuse or dry "
                    "coolers at a fraction of chiller energy. The twin ends here "
                    "deliberately: the heat does not disappear."
                ),
            ),
        ),
        RackRegion(
            id="sensors", kind="sensor", label="Leak / flow / temp",
            x=78, y=75, w=20, h=8,
            description=L(
                standard=(
                    "The loop's instrumentation: rope-style leak sensors along "
                    "the manifolds, drip trays under quick disconnects, and "
                    "flow and temperature probes on every branch. This is what "
                    "the verify phase exercises branch by branch, and what the "
                    "management plane watches forever after — the XE9712 twin's "
                    "'liquid before silicon' interlock is, concretely, these "
                    "sensors saying yes."
                ),
                novice=(
                    "The loop's sensors. Rope-style leak sensors, cables that "
                    "raise an alarm when they get wet, run along the manifolds. "
                    "Drip trays sit under the quick-disconnect couplings. Probes "
                    "on every branch measure how much coolant is flowing and how "
                    "warm it is. During the verify phase of the trace these are "
                    "tested one branch at a time, and afterwards the management "
                    "software watches them for as long as the rack runs. The "
                    "XE9712 twin will not power its chips until coolant is "
                    "confirmed, a rule it calls liquid before silicon. In practice "
                    "that confirmation is these sensors saying yes."
                ),
                expert=(
                    "Rope leak sensors on the manifolds, drip trays under QDs, "
                    "flow and temperature probes per branch. Exercised branch by "
                    "branch in verify and watched by the management plane "
                    "thereafter; the XE9712 twin's liquid-before-silicon interlock "
                    "is these sensors saying yes."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Rack standard", value="OCP ORv3 · 21-inch open rack"),
        Stat(label="Power envelope", value="33–264 kW today (33 kW shelves) · 480 kW roadmap"),
        Stat(label="Rack heights", value="44 OU (IR7044) · 50 OU (IR7050)"),
        Stat(label="CDU", value="PowerCool RCDU — up to 160 kW (Dell rating), redundant pumps"),
        Stat(label="Air-side catch", value="eRDHx rear door · up to 60% cooling-energy savings (Dell claim)"),
        Stat(label="Heat split at load", value="~90% liquid · ~10% air (door-captured) — illustrative"),
        Stat(label="Coolant", value="Treated propylene-glycol mix (e.g. PG25)"),
        Stat(label="Service", value="Blind-mate dry-break quick disconnects per bay"),
    ],
    photo=LOOP_ILLO,
    sources=[
        SourceLink(
            label="Dell announcement — IR7000, PowerCool at OCP 2024",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~10~dell-servers-storage-at-ocp.htm",
        ),
        SourceLink(
            label="Dell — cooling and computing innovations (eRDHx, RCDU)",
            url="https://www.dell.com/en-us/blog/power-future-ai-dell-cooling-servers/",
        ),
        SourceLink(
            label="Dell IR7000 Integrated Rack specification sheet (44/50 OU, 33 kW shelves)",
            url="https://www.delltechnologies.com/assetlink/doc/en-us/dell-ir7000-spec-sheet-en-dl1m1au-original.pdf",
        ),
        SourceLink(
            label="Dell — data center power and cooling (PowerCool RCDU, up to 160 kW)",
            url="https://www.dell.com/en-us/shop/data-center-servers/sf/poweredge-power-cooling-servers",
        ),
        SourceLink(
            label="Dell AI Factory announcement, Nov 2024 — IR5000, XE9685L (96 GPUs per rack)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~11~dell-ai-factory.htm",
        ),
        SourceLink(
            label="Dell Integrated Rack Scalable Systems",
            url="https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/integrated-rack-scalable-systems",
        ),
        SourceLink(
            label="Open Compute Project — Open Rack v3",
            url="https://www.opencompute.org/projects/rack-and-power",
        ),
    ],
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# Where the coolant and the power travel on this drawing, for the moving
# markers on the thermal page. The geometry follows the regions above (the
# drawing is stylized, and so are these lines); the rates are never stated
# here: they are the trace's ``flow_lpm`` and ``it_load_watts``. Every
# coolant line shares one label because it is one loop: the legend gives the
# rack's flow once and no line claims a share of it.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_SUPPLY_X = _R["manifold-supply"].x + _R["manifold-supply"].w / 2
_RETURN_X = _R["manifold-return"].x + _R["manifold-return"].w / 2
_CDU_Y = _R["cdu"].y + 2
_GAP_Y = (_R["manifold-return"].y + _R["manifold-return"].h + _R["cdu"].y) / 2
_LOOP = dict(kind="coolant", label="Rack coolant loop", rate_field="flow_lpm", unit="L/min")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="supply", **_LOOP,
        points=[(_SUPPLY_X, _CDU_Y), (_SUPPLY_X, _R["manifold-supply"].y + 3)],
    ),
    *[
        FlowPath(
            id=f"branch-{r.id}", **_LOOP,
            points=[
                (_R["manifold-supply"].x + _R["manifold-supply"].w, r.y + r.h / 2),
                (_R["manifold-return"].x, r.y + r.h / 2),
            ],
        )
        for r in ANATOMY.regions if r.kind == "coldplate"
    ],
    FlowPath(
        id="return", **_LOOP,
        points=[
            (_RETURN_X, _R["manifold-return"].y + 3),
            (_RETURN_X, _GAP_Y),
            (_R["cdu"].x + _R["cdu"].w - 6, _GAP_Y),
            (_R["cdu"].x + _R["cdu"].w - 6, _CDU_Y),
        ],
    ),
    FlowPath(
        id="it-power", kind="power", label="IT load on the busbar",
        rate_field="it_load_watts", unit="W",
        points=[
            (_R["power-shelf"].x + 4, _R["power-shelf"].y + _R["power-shelf"].h - 0.8),
            (_R["power-shelf"].x + _R["power-shelf"].w - 4, _R["power-shelf"].y + _R["power-shelf"].h - 0.8),
        ],
    ),
]})
