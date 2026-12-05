"""The narrated tour of the PowerRack delivery — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over three racks on a customer's floor, peel them from
the boundary you can see (site services and docks), to each rack's shared
plant, to the payload and its factory cabling, pin the delivery trace at
the moments that carry the story, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked
in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``nothing-cabled-on-site``: with the racks in
production, the ledger reads 70 connections made at the factory, 8 made on
site, and none of those 8 inside a rack. Every claim the scripts make is
one the engine, the anatomy or ``tests/test_engine.py`` already makes; the
trace index named in each beat is the step whose description says the same
thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  the boundary: site services and the docks on each rack's edge
    1  each rack's shared plant: rack controller, power shelves, cooling
    2  the payload and the factory cabling behind it
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import SITE_KINDS, RackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "nothing-cabled-on-site"

_BOUNDARY = 0
_PLANT = 1
_PAYLOAD = 2


def layer_map(anatomy: RackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in SITE_KINDS or region.kind == "dock":
            layers[region.id] = _BOUNDARY
        elif region.kind in {"compute", "switch", "storage", "cabling"}:
            layers[region.id] = _PAYLOAD
        else:
            layers[region.id] = _PLANT
    return layers


def build_tour(anatomy: RackAnatomy) -> Tour:
    """The PowerRack tour, framed against ``anatomy``."""

    def ids(*kinds: str) -> list[str]:
        return [r.id for r in anatomy.regions if r.kind in kinds]

    def frame(*region_ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, region_ids, pad=pad)

    docks = ids("dock")
    site = ids(*sorted(SITE_KINDS))
    ircs = ids("management")
    payload = ids("compute", "switch", "storage")
    cabling = ids("cabling")
    power_docks = [d for d in docks if d.startswith("power-in-")]
    coolant_docks = [d for d in docks if d.startswith("coolant-in-")]
    uplink_docks = [d for d in docks if d.startswith("uplinks-")]

    steps = [
        TourStep(
            id="three-racks-one-boundary",
            title="Three racks, and the line around each",
            script=L(
                novice=(
                    "These are three racks, tall cabinets of equipment, as "
                    "they will stand in a customer's data centre. One "
                    "holds computers, one holds network switches, one "
                    "holds storage. Dell sells each of them, finished, "
                    "under the name PowerRack. Above them are the "
                    "building's electricity and network lines, and below "
                    "them the building's cooling water. Keep an eye on "
                    "the edge of each rack. This whole tour is about what "
                    "crosses that edge and what never does. Dell "
                    "announced these racks in May 2026. Right now, none "
                    "of them has been built."
                ),
                standard=(
                    "This is Dell PowerRack: a compute rack, a networking "
                    "rack and an Exascale storage rack, drawn where they "
                    "will stand on a customer's floor. The site's own "
                    "services are outside them, power and the site "
                    "network above, facility water below. The subject of "
                    "this tour is the boundary of each rack: what is done "
                    "inside it, and where. Dell announced the family on "
                    "May 18, 2026, with compute available first. At this "
                    "point the order is fixed and nothing is built."
                ),
                expert=(
                    "PowerRack: compute, networking, Exascale storage; "
                    "site services outside. The subject is the rack "
                    "boundary. Order fixed, ledger empty."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOUNDARY,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="cabled-at-the-factory",
            title="Every cable inside, plugged in at the factory",
            script=L(
                novice=(
                    "Now we look inside the racks, and we are in Dell's "
                    "factory. The machines are bolted in. Each one is "
                    "joined to the rack's power, to its network panel, to "
                    "its small management computer and, in two of the "
                    "racks, to its cooling pipes. The strip on the right "
                    "of each rack stands for all of that wiring. In this "
                    "picture it comes to 70 connections; a real rack has "
                    "many more, and Dell has not published how many. "
                    "Usually this is done on the data centre floor and "
                    "takes days or weeks. Here it is done before the rack "
                    "ever leaves the factory."
                ),
                standard=(
                    "Inside the racks, at the factory. Devices are racked "
                    "and every connection inside each rack is made: "
                    "busbar, patch field, management, and coolant on the "
                    "two liquid-cooled racks. The ledger gains all 70 of "
                    "the drawing's in-rack connections in this step. A "
                    "real rack has far more, a count Dell does not "
                    "publish. Dell's blog calls this the days or weeks of "
                    "on-site assembly and wiring that a factory-built "
                    "rack removes. The work still happens. It happens "
                    "here."
                ),
                expert=(
                    "Factory integration: all 70 internal connections "
                    "made, 20 compute, 36 networking, 14 storage. "
                    "Drawing's counts."
                ),
            ),
            camera=frame(*payload, *cabling),
            region_ids=[*payload, *cabling],
            layer_reveal=_PAYLOAD,
            trace_cursor=1,
            duration_ms=32_000,
        ),
        TourStep(
            id="tested-as-a-unit",
            title="Each rack run as one machine before it ships",
            script=L(
                novice=(
                    "This is the slowest part of the whole story. Each "
                    "finished rack is switched on in the factory and run "
                    "hard, as one complete machine, with its management "
                    "computer, marked IRC, watching everything and "
                    "writing down the results. A cable in the wrong "
                    "socket or a leaking pipe joint is found here, where "
                    "it takes minutes to fix. Dell says every rack is "
                    "tested this way. Dell does not say how long it "
                    "takes, so the three days in this model are a guess. "
                    "This is where the effort that the customer no "
                    "longer sees has gone."
                ),
                standard=(
                    "The longest stage of the trace. Each rack is "
                    "powered, cooled and exercised as a complete system, "
                    "and its Integrated Rack Controller, the IRC, records "
                    "what it sees as the rack's reference. Dell states "
                    "that every rack-scale system is tested end to end "
                    "before it leaves; it does not publish how long that "
                    "takes, so the duration here is illustrative. This is "
                    "the honest cost of a turnkey rack. A fault found "
                    "here costs minutes. The same fault found on a data "
                    "hall floor costs days."
                ),
                expert=(
                    "Max dwell: per-rack end-to-end test, IRC reference "
                    "record. Ledger unchanged. Duration unpublished."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*ircs, *payload, *cabling],
            layer_reveal=_PAYLOAD,
            trace_cursor=2,
            duration_ms=32_000,
        ),
        TourStep(
            id="shipped-whole",
            title="Shipped whole",
            script=L(
                novice=(
                    "The racks travel to the customer in one piece, with "
                    "every machine bolted in and every cable still "
                    "plugged in. Nothing is connected or disconnected on "
                    "the way, so the counters stay where they were: 70 "
                    "connections made at the factory, none made anywhere "
                    "else."
                ),
                standard=(
                    "The racks ship assembled, devices in place and "
                    "in-rack cabling untouched, each carrying its factory "
                    "record in its controller. The ledger does not move "
                    "in transit: 70 made at the factory, none anywhere "
                    "else. How Dell packs a populated liquid-cooled rack "
                    "is not published."
                ),
                expert="Ships populated and cabled. Ledger 70 / 0.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_PAYLOAD,
            trace_cursor=3,
            duration_ms=20_000,
        ),
        TourStep(
            id="power-then-water",
            title="Power lands, then water",
            script=L(
                novice=(
                    "The racks are in place in the customer's building. "
                    "An electrician connects the building's electricity "
                    "at the top edge of each rack: three connections. "
                    "Then the cooling water is joined at the bottom edge "
                    "of the two racks that are cooled by liquid: two "
                    "more. Each connection stops at the rack's edge. The "
                    "big machines stay off until the water is flowing, "
                    "because a liquid-cooled chip with no liquid "
                    "overheats in seconds."
                ),
                standard=(
                    "On site, the first landings. Feeds are terminated at "
                    "each rack's power dock, three entries in the ledger, "
                    "and the rack controllers wake on standby. Then "
                    "facility water is joined at the coolant docks of the "
                    "two liquid-cooled racks, two more. Each landing "
                    "joins a site service to a dock and goes no further. "
                    "The controllers hold the payload off until flow is "
                    "confirmed: liquid before silicon, as in the XE9712 "
                    "and XE8812 twins."
                ),
                expert=(
                    "Site landings: 3 power, then 2 coolant, service to "
                    "dock only. Payload held until flow."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["site-power", "facility-water", *power_docks, *coolant_docks],
            layer_reveal=_PAYLOAD,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="trunks-not-cables",
            title="Trunks at the dock, not cables behind a device",
            script=L(
                novice=(
                    "Last come the network cables. Each rack has a panel "
                    "on its top edge, and bundles of cable from the "
                    "building's network plug in there: three more "
                    "connections, eight in all. Nobody runs a cable from "
                    "one machine to another across the room. The racks "
                    "reach each other through these panels."
                ),
                standard=(
                    "The last landings: uplinks and rack-to-rack trunks "
                    "at each rack's uplink dock. Three more entries, "
                    "eight on site in all, none remaining. Racks reach "
                    "each other dock to site network to dock. No one "
                    "cables a compute port to a switch port by hand on "
                    "site, which is where a fabric built in place picks "
                    "up its hardest faults."
                ),
                expert=(
                    "3 data landings at uplink docks; site ledger closes "
                    "at 8. No device-to-device cabling on site."
                ),
            ),
            camera=frame("site-network", "site-power", *uplink_docks, *ircs, pad=3.0),
            region_ids=["site-network", *uplink_docks],
            layer_reveal=_PAYLOAD,
            trace_cursor=7,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The racks have been delivered, and the site's "
                        "electricity, cooling water and network cables "
                        "have all been connected at the edge of each rack. "
                        "Racks put together on site can take days or weeks "
                        "of assembly and wiring. How long after delivery "
                        "does Dell claim these racks can be running real "
                        "work?"
                    ),
                    standard=(
                        "The last landings are made at the docks of all "
                        "three racks. How long after delivery does Dell "
                        "claim a PowerRack is in production?"
                    ),
                    expert=(
                        "Dell's claimed time from delivery to production?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "Several days. Even with the wiring inside "
                                "each rack already done, connecting and "
                                "checking three racks takes about a "
                                "working week."
                            ),
                            standard=(
                                "Several days: landing and checking three "
                                "racks still takes most of a week."
                            ),
                            expert=(
                                "Several days."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "A few weeks. Building at the factory "
                                "removes some of the work, but most of the "
                                "time on site is still needed."
                            ),
                            standard=(
                                "A few weeks: the factory build trims the "
                                "schedule but not by much."
                            ),
                            expert=(
                                "A few weeks."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "About six and a half hours. Only eight "
                                "connections are made on site, and each "
                                "one joins a site service to the edge of a "
                                "rack."
                            ),
                            standard=(
                                "About six and a half hours: only eight "
                                "connections are made on site, each at a "
                                "dock."
                            ),
                            expert=(
                                "Six and a half hours."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "Dell claims the racks are in production six and a "
                        "half hours after delivery. The count of "
                        "connections shows why that is possible. Seventy "
                        "were made at the factory and only 8 on site: "
                        "three for power, two for cooling water and three "
                        "for data, each one between a site service and the "
                        "edge of a rack. The number of connections made "
                        "inside a rack on site is zero, and it has been "
                        "zero on every step. The days of assembly and "
                        "testing did not disappear. They were done at the "
                        "factory."
                    ),
                    standard=(
                        "Six and a half hours after delivery is Dell's "
                        "claim. The ledger reads 70 connections made at "
                        "the factory and 8 made on site: three power, two "
                        "coolant, three data, each one between a site "
                        "service and a dock. In-rack connections made on "
                        "site is zero, counted from the ledger, on every "
                        "step. The days of integration and test did not "
                        "vanish; they moved to the factory."
                    ),
                    expert=(
                        "Dell's claim: six and a half hours. Ledger: 70 "
                        "factory, 8 site (three power, two coolant, three "
                        "data), zero in-rack on site. Integration and test "
                        "moved to the factory."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Nothing cabled inside a rack on site",
            script=L(
                novice=(
                    "This is the moment the tour has been heading for. "
                    "The three racks are working, six and a half hours "
                    "after they were delivered, which is the time Dell "
                    "promises. Look at the counters. Seventy connections "
                    "were made at the factory. Eight were made here, and "
                    "all eight are the lit points on the edges of the "
                    "racks: three for electricity, two for cooling "
                    "water, three for the network. The counter for "
                    "connections made inside a rack at the site reads "
                    "zero. It has read zero on every step. Nobody in "
                    "this building ever reached inside a rack."
                ),
                standard=(
                    "This is the idea the product is built around. The "
                    "racks are in production, six and a half hours after "
                    "delivery by Dell's claim, and the ledger reads 70 "
                    "connections made at the factory and 8 made on site: "
                    "three power, two coolant, three data, each one "
                    "between a site service and a dock. In-rack "
                    "connections made on site is zero. That number is "
                    "counted from the ledger, not written down, and it "
                    "has been zero on every step. The networking rack's "
                    "eight switches are forwarding: more than 800 "
                    "terabits per second, by Dell's figure."
                ),
                expert=(
                    "Online at 6.5 h (Dell). Ledger 70 factory, 8 site "
                    "(3/2/3), in-rack on site 0 on every step, counted. "
                    ">800 Tb/s from 8 switches."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*site, *docks],
            layer_reveal=_PAYLOAD,
            trace_cursor=9,
            duration_ms=40_000,
        ),
        TourStep(
            id="where-the-cost-went",
            title="Where the cost went",
            script=L(
                novice=(
                    "From the outside again. Six and a half hours sounds "
                    "almost too quick, so it is worth being clear about "
                    "what happened. The slow, careful work of wiring and "
                    "testing was not skipped. It was done earlier, in the "
                    "factory, over days. What the customer bought is "
                    "that the work happened somewhere it could be done "
                    "well and checked properly. And remember that Dell "
                    "released the three racks at different times in "
                    "2026, so three arriving together is this model's "
                    "example."
                ),
                standard=(
                    "Back outside. The short site time is real only "
                    "because of the long factory stages before it: "
                    "integration and the end-to-end test took days in "
                    "this trace, and Dell does not publish their real "
                    "length. Two cautions. Dell's blog supports its "
                    "six-hour figure with a study of its deployment "
                    "services on a four-server build, not a PowerRack. "
                    "And the three racks had staggered availability "
                    "through 2026, so this delivery is the twin's "
                    "scenario."
                ),
                expert=(
                    "Cost moved to factory integration and burn-in. "
                    "Six-hour evidence is a services study; staggered "
                    "GA makes this a scenario."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOUNDARY,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="powerrack-tour",
        title="Three PowerRacks, from factory to production",
        intro=L(
            novice=(
                "A guided walk through how three finished racks get from "
                "Dell's factory to doing real work, narrated step by "
                "step. Sit back and watch, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through a PowerRack delivery, factory to "
                "production. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated delivery walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: RackAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
