"""Site-anatomy data: three Dell PowerRack racks on a customer's floor.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: favor a correct mental model over exact rack millimetres (project
scope guardrail).

The view is a front elevation of three racks standing side by side, one of
each PowerRack kind (compute, networking, Exascale storage), with the site's
own services drawn outside them: power feeds and the site network across
the top, facility water across the bottom. The lesson is the boundary. Each
rack is a closed unit with its own Integrated Rack Controller; the only
places a site service touches a rack are the docks on its top and bottom
edges; and the list of connections that rides with the map
(``ANATOMY.connections``) has exactly two kinds, the many that stay inside
one rack and the few that join a site service to a dock. Nothing joins a
site service to a device, and nothing joins two racks except through the
site network. Tests pin all of that.

What is sourced and what is not: eight PowerSwitch SN6600 switches per
networking rack and "more than 800 Tb/s" are Dell's figures as reported by
DCD. Dell has published no rack elevation, tray count, cable count or power
figure for any PowerRack, so the four compute trays, four storage nodes and
the connection counts are the drawing's, and the copy says so.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import SITE_KINDS, Connection, RackAnatomy, RackRegion, SourceLink, Stat

RACKS = ["compute", "network", "storage"]
#: Racks whose payload is liquid-cooled in this drawing, so they carry a
#: coolant dock. The storage rack is drawn air-cooled (Dell has not said).
LIQUID_RACKS = ["compute", "network"]

#: Dell's figure, as reported by DCD: eight PowerSwitch SN6600 per rack.
SWITCHES_PER_RACK = 8
#: Per-switch capacity in Tb/s. Not from a Dell spec sheet: it is the
#: Spectrum-6 class figure a reseller listing gives for the SN6600-LD, and
#: it is the only per-switch number consistent with Dell's "more than 800
#: Tb/s" from eight switches (8 x 102.4 = 819.2).
SWITCH_TBPS = 102.4

_TAG = {"compute": "c", "network": "n", "storage": "s"}
_X0 = {"compute": 2.0, "network": 35.0, "storage": 68.0}
_RACK_W = 30.0
_TOP = 11.0
_BOTTOM = 62.0
_PAYLOAD_Y = 21.5
_PAYLOAD_H = 30.0

_DEVICE = {
    "compute": ("compute", 4, "GPU compute tray"),
    "network": ("switch", SWITCHES_PER_RACK, "SN6600"),
    "storage": ("storage", 4, "Exascale storage node"),
}

_RACK_NAME = {
    "compute": "PowerRack for compute",
    "network": "PowerRack for networking",
    "storage": "PowerRack for Exascale storage",
}

_DEVICE_DESC = {
    "compute": (
        "A liquid-cooled GPU compute tray, one of four drawn. Dell's blog "
        "says PowerRack for compute carries direct liquid-cooled GPU "
        "systems across more than one GPU generation and is pre-validated "
        "at the factory; it does not publish a tray count, so four stand in "
        "for however many the ordered platform holds. The XE9712 and XE8812 "
        "twins are what one of these trays does once it has power. Its "
        "power, coolant, data and management connections were all made "
        "before the rack left the factory."
    ),
    "network": (
        "One Dell PowerSwitch SN6600, one of the eight in a networking "
        "rack (Dell's count, reported by DCD, which gives the model as "
        "SN6600-L-D). Eight of them are Dell's 'more than 800 Tb/s' of "
        "switching in one rack; the twin's arithmetic uses 102.4 Tb/s per "
        "switch, a Spectrum-6 class figure from a reseller listing that "
        "Dell's own pages did not confirm when this was written. The "
        "DellPowerSwitchSN6600 twin is this switch on its own, and the "
        "SN6000 twin is the fabric such switches form. Its power, coolant "
        "and management connections were made at the factory; what the "
        "site adds are the cables that leave the rack."
    ),
    "storage": (
        "An Exascale storage node, one of four drawn. Dell describes "
        "PowerRack for Exascale storage as a software-defined system for "
        "environments of 10 PB and more, with file, object and (from the "
        "first half of 2027, per Dell) block personalities on one "
        "hardware platform, and quotes up to 6 TB/s of reads per rack for "
        "the Lightning file system from its own internal analysis. The "
        "node count per rack is not published. The DellExascale twin "
        "follows a read through these nodes."
    ),
}

_IRC_DESC = L(
    standard=(
        "The Dell Integrated Rack Controller (IRC), one per rack: "
        + term(
            "Integrated Rack Controller",
            "the controller that makes the rack answer as one system",
        )
        + ". It talks to every device's own management controller, to the "
        "power shelves and to the coolant plant, and Dell's May 2026 "
        "release of it adds remote device connectivity and orchestration "
        "across the whole rack. It is why a rack can be tested as a unit "
        "at the factory and rechecked against that test on site: the same "
        "controller holds the record in both places. The PhysicsCDU twin "
        "models the IRC as the policy plane that decides what gives when "
        "cooling runs short; here it is the witness to how the rack was "
        "built."
    ),
    novice=(
        "The rack's own controller, which Dell calls the Integrated Rack "
        "Controller, or IRC. There is one in every rack. Its job is to "
        "make a whole rack of separate machines behave like a single "
        "system. It talks to the small management computer inside every "
        "device, to the shelves that supply power and to the equipment "
        "that pumps the cooling liquid. The version Dell released in May "
        "2026 adds the ability to reach every device from somewhere else "
        "and to coordinate work across the whole rack. This is why a rack "
        "can be tested as one unit at the factory and then checked against "
        "that same test when it arrives: the same controller keeps the "
        "record in both places. Another twin in this repo, PhysicsCDU, "
        "shows this controller deciding what to cut back when cooling runs "
        "short. In this twin its role is that of a witness to how the rack "
        "was built."
    ),
    expert=(
        "The Integrated Rack Controller, one per rack: it talks to every "
        "device BMC, the power shelves and the coolant plant, and the May "
        "2026 release adds remote device connectivity and rack-wide "
        "orchestration. It holds the factory test record the rack is "
        "rechecked against on site. PhysicsCDU models it as the policy "
        "plane; here it is the witness to the build."
    ),
)

_SHELF_DESC = L(
    standard=(
        "The rack's power shelves and busbar: the shelves convert the site's "
        "AC feeds to DC, and the busbar, a metal bar running the height of the "
        "rack, carries it to every device. The devices clip onto the busbar "
        "at the factory, so the only power work on site is landing the feeds "
        "at the dock above. Dell has not published a power figure for any "
        "PowerRack; the related PowerCool CDU C7000 is rated for more than "
        "220 kW, which gives the scale."
    ),
    novice=(
        "How electricity gets around inside the rack. The building "
        "supplies alternating current. Shelves in the rack convert it to "
        "direct current, the kind the equipment uses. A busbar, a thick "
        "metal bar that runs the full height of the rack, then carries "
        "that current to every device. The devices are clipped onto the "
        "bar at the factory. So the only electrical work left to do on "
        "site is to connect the building's supply at the power dock above. "
        "Dell has not published how much power any PowerRack uses. A "
        "related product, the PowerCool CDU C7000 cooling unit, is rated "
        "to remove more than 220 kW of heat, which gives an idea of the "
        "scale."
    ),
    expert=(
        "Power shelves and busbar: shelves rectify the site's AC feeds and "
        "the full-height busbar distributes DC. Devices are clipped on at "
        "the factory, so site power work is landing feeds at the dock. No "
        "PowerRack power figure is published; the related PowerCool CDU "
        "C7000 is rated above 220 kW."
    ),
)

_CABLING_DESC = L(
    standard=(
        "The cabling inside the rack: power drops, data cables from each "
        "device to the rack's patch field, and the management wiring to the "
        "Integrated Rack Controller. In a rack assembled on site this is the "
        "slow, error-prone part, and Dell's blog names it as the 'days or "
        "weeks' a factory-integrated rack removes. Here every one of these "
        "runs is made, labelled and tested at the factory. The strip stands "
        "for a real rack's hundreds or thousands of cables, a count Dell has "
        "not published."
    ),
    novice=(
        "All the wires inside the rack. There are power leads, data cables "
        "that run from each device to a panel of sockets called the patch "
        "field, and the wiring that connects each device to the rack's "
        "controller. When a rack is put together in the data centre, this "
        "is the slow part and the part where mistakes get made. Dell's "
        "blog says a rack built at the factory saves 'days or weeks' of "
        "exactly this work. Here every one of these cables is fitted, "
        "labelled and tested at the factory. The single strip in the "
        "drawing stands for the hundreds or thousands of cables in a real "
        "rack. Dell has not published the real count."
    ),
    expert=(
        "In-rack cabling: power drops, device-to-patch-field data runs and "
        "management wiring to the IRC. This is the 'days or weeks' Dell's "
        "blog says factory integration removes; every run is made, "
        "labelled and tested there. The strip stands for hundreds or "
        "thousands of cables, a count Dell has not published."
    ),
)

_CDU_DESC = L(
    standard=(
        "In-rack coolant distribution: pumps and a liquid-to-liquid heat "
        "exchanger that carry the devices' heat to facility water without the "
        "two liquids mixing. Dell announced the 4U PowerCool CDU C7000 with "
        "PowerRack: more than 220 kW of cooling, facility water as warm as "
        "40 °C (Dell's internal testing), available in the third quarter of "
        "2026 according to Dell. Whether every PowerRack carries one is not "
        "published. The rack's internal loop is filled and pressure-tested at "
        "the factory; the site connects only the facility side, at the dock "
        "below. The PhysicsCDU twin is this box's physics."
    ),
    novice=(
        "The cooling equipment inside the rack. It has pumps, and a heat "
        "exchanger in which the rack's warm liquid passes its heat to the "
        "building's water without the two liquids ever mixing. Dell "
        "announced a unit of this kind, the PowerCool CDU C7000, at the "
        "same time as PowerRack. It is four rack units tall and can remove "
        "more than 220 kW of heat. By Dell's own internal testing it works "
        "with building water as warm as 40 °C. Dell says it will be "
        "available in the third quarter of 2026. Dell has not said whether "
        "every PowerRack contains one. The pipes inside the rack are "
        "filled with liquid and tested under pressure at the factory. On "
        "site, only the building's side is connected, at the dock below. "
        "The PhysicsCDU twin in this repo covers the physics of this box."
    ),
    expert=(
        "In-rack CDU: pumps and a liquid-to-liquid heat exchanger to "
        "facility water. Dell announced the 4U PowerCool CDU C7000 with "
        "PowerRack: above 220 kW, facility water to 40 °C (Dell's internal "
        "testing), availability stated for Q3 2026. Whether every "
        "PowerRack carries one is unpublished. The internal loop is filled "
        "and pressure-tested at the factory; the site connects the "
        "facility side only. See PhysicsCDU."
    ),
)

_POWER_DOCK_DESC = L(
    standard=(
        "Where the site's power feeds land on the rack. This is one of the "
        "few connections made on site, and it is made at the rack's edge: "
        "an electrician terminates the feeds here and goes no further in. "
        "Everything downstream of this point was wired at the factory."
    ),
    novice=(
        "The place where the building's electricity is connected to the "
        "rack. It is one of the very few connections made after the rack "
        "arrives. It is made at the edge of the rack. An electrician "
        "fastens the supply cables here and goes no further inside. "
        "Everything beyond this point was wired at the factory."
    ),
    expert=(
        "The site feeds' landing point, at the rack's edge. One of the few "
        "site-made connections; everything downstream is factory wiring."
    ),
)

_UPLINK_DOCK_DESC = L(
    standard=(
        "Where cables that leave the rack are landed: uplinks to the site's "
        "network and trunks to neighbouring racks. Inside the rack, every "
        "device was already cabled to this patch field at the factory, so "
        "the site plugs trunks in here and never reaches behind a device. "
        "The number of trunks a real rack lands is not published; the drawing "
        "counts one landing per rack."
    ),
    novice=(
        "The place where cables that leave the rack are plugged in. Some, "
        "called uplinks, go to the rest of the building's network. Others, "
        "called trunks, are bundles that go to the racks next door. Inside "
        "the rack, every device was already connected to this panel of "
        "sockets at the factory. So the people on site plug the trunks in "
        "here and never have to reach behind a device. How many trunks a "
        "real rack needs has not been published. The drawing counts one "
        "connection for each rack."
    ),
    expert=(
        "The landing for uplinks and inter-rack trunks. Every device was "
        "factory-cabled to this patch field, so the site never reaches "
        "behind a device. The trunk count is unpublished; one landing per "
        "rack is drawn."
    ),
)

_COOLANT_DOCK_DESC = L(
    standard=(
        "Where facility water joins the rack: a supply and a return line, "
        "drawn as one landing. The loop inside the rack, from the coolant "
        "plant to every cold plate, was filled and leak-tested at the "
        "factory. The site joins the building's side and nothing else."
    ),
    novice=(
        "The place where the building's cooling water is connected to the "
        "rack. There are two pipes, one bringing water in and one taking "
        "it away, and the drawing shows them as a single connection. The "
        "pipework inside the rack, from the cooling equipment to the metal "
        "cooling block on every chip, was filled and tested for leaks at "
        "the factory. The people on site connect the building's side and "
        "nothing else."
    ),
    expert=(
        "Facility water supply and return, drawn as one landing. The "
        "internal loop from plant to cold plates was filled and "
        "leak-tested at the factory; the site joins only the building's "
        "side."
    ),
)


def _rid(name: str, rack: str) -> str:
    return f"{name}-{_TAG[rack]}"


def device_ids(rack: str) -> list[str]:
    """Region ids of one rack's payload devices, top to bottom."""
    _, count, _ = _DEVICE[rack]
    return [_rid(f"dev{i}", rack) for i in range(1, count + 1)]


def _rack(rack: str) -> list[RackRegion]:
    x0 = _X0[rack]
    kind, count, noun = _DEVICE[rack]
    pitch = _PAYLOAD_H / count
    dev_h = round(pitch * 0.92, 2)
    regions = [
        RackRegion(
            id=_rid("power-in", rack), kind="dock", label="Power in",
            x=x0, y=_TOP, w=9, h=3.5, rack=rack, description=_POWER_DOCK_DESC,
        ),
        RackRegion(
            id=_rid("uplinks", rack), kind="dock", label="Uplinks",
            x=x0 + 10, y=_TOP, w=9, h=3.5, rack=rack,
            description=_UPLINK_DOCK_DESC,
        ),
        RackRegion(
            id=_rid("irc", rack), kind="management", label="IRC",
            x=x0 + 20, y=_TOP, w=10, h=3.5, rack=rack, description=_IRC_DESC,
        ),
        RackRegion(
            id=_rid("shelf", rack), kind="power", label="Power shelves + busbar",
            x=x0, y=16, w=_RACK_W, h=4, rack=rack, description=_SHELF_DESC,
        ),
    ]
    for i, dev in enumerate(device_ids(rack)):
        regions.append(
            RackRegion(
                id=dev, kind=kind, label=f"{noun} {i + 1}",
                x=x0, y=round(_PAYLOAD_Y + pitch * i, 2), w=23, h=dev_h,
                rack=rack, description=_DEVICE_DESC[rack],
            )
        )
    regions.append(
        RackRegion(
            id=_rid("cabling", rack), kind="cabling", label="Factory cabling",
            x=x0 + 24, y=_PAYLOAD_Y, w=6, h=_PAYLOAD_H, rack=rack,
            description=_CABLING_DESC,
        )
    )
    if rack in LIQUID_RACKS:
        regions += [
            RackRegion(
                id=_rid("cdu", rack), kind="cdu", label="Coolant distribution",
                x=x0, y=53, w=_RACK_W, h=4, rack=rack, description=_CDU_DESC,
            ),
            RackRegion(
                id=_rid("coolant-in", rack), kind="dock", label="Coolant in",
                x=x0, y=58.5, w=_RACK_W, h=3.5, rack=rack,
                description=_COOLANT_DOCK_DESC,
            ),
        ]
    else:
        regions.append(
            RackRegion(
                id=_rid("air", rack), kind="air", label="Fans and rear airflow",
                x=x0, y=53, w=_RACK_W, h=_BOTTOM - 53, rack=rack,
                description=(
                    "Fans and rear airflow for the storage rack. Dell has "
                    "not said how PowerRack for Exascale storage is cooled; "
                    "storage nodes dissipate far less than GPU trays, so "
                    "this rack is drawn air-cooled, and that is the "
                    "drawing's assumption. The consequence is the point: "
                    "this rack has no coolant dock, so the site lands two "
                    "services on it, not three."
                ),
            )
        )
    return regions


def rack_regions(rack: str) -> list[str]:
    """Every region id belonging to one rack, in drawing order."""
    return [r.id for r in _rack(rack)]


_REGIONS: list[RackRegion] = [
    RackRegion(
        id="site-power", kind="sitepower", label="Site power feeds",
        x=2, y=1, w=96, h=3.6,
        description=L(
            standard=(
                "The building's power: the feeds an electrician brings to each "
                "rack position before the racks arrive. It belongs to the "
                "site, not to any rack, and it is drawn outside all three. "
                "Landing a feed on each rack's power dock is one of the three "
                "kinds of work left for the site."
            ),
            novice=(
                "The building's electricity. An electrician runs supply "
                "cables to the spot where each rack will stand, before the "
                "racks are delivered. This supply belongs to the building "
                "and not to any rack, so it is drawn outside all three "
                "racks. Connecting a supply cable at each rack's power "
                "dock is one of the three kinds of work left for the site "
                "to do."
            ),
            expert=(
                "Site power: feeds run to each position ahead of delivery, "
                "owned by the site and drawn outside the racks. Landing "
                "them at each power dock is one of three kinds of site "
                "work."
            ),
        ),
    ),
    RackRegion(
        id="site-network", kind="sitenetwork", label="Site network: uplinks and rack-to-rack trunks",
        x=2, y=5.4, w=96, h=3.6,
        description=L(
            standard=(
                "The site's network: the uplinks to the rest of the data "
                "centre and the trunks that run between racks. Racks do not "
                "cable to each other device by device. A compute rack reaches "
                "the networking rack through trunks landed at each rack's "
                "uplink dock, which is why the drawing routes every "
                "rack-to-rack connection through this band. How many trunks a "
                "given design needs is a fabric question (the SN6000 twin) "
                "and is not published for PowerRack."
            ),
            novice=(
                "The building's network. It includes the connections to "
                "the rest of the data centre, called uplinks, and the "
                "bundles of cable that run from rack to rack, called "
                "trunks. Racks are not wired to each other one device at a "
                "time. A rack of servers reaches the rack of network "
                "switches through trunks, and each trunk is plugged in at "
                "a rack's uplink dock. That is why every rack-to-rack "
                "connection in the drawing passes through this band. How "
                "many trunks a particular design needs depends on the "
                "design of the network, which the SN6000 twin in this repo "
                "covers. Dell has not published a number for PowerRack."
            ),
            expert=(
                "Site network: uplinks and inter-rack trunks. Racks "
                "connect trunk to uplink dock, never device to device, so "
                "every rack-to-rack path is drawn through this band. Trunk "
                "count is a fabric design question (see the SN6000 twin) "
                "and unpublished for PowerRack."
            ),
        ),
    ),
    *[r for rack in RACKS for r in _rack(rack)],
    RackRegion(
        id="facility-water", kind="facility", label="Facility water",
        x=2, y=65, w=96, h=4,
        description=L(
            standard=(
                "The building's water loop, where the liquid-cooled racks' "
                "heat finally leaves. Dell says the PowerCool CDU C7000 "
                "accepts facility water up to 40 °C in its own testing, "
                "warm enough that many sites can reject the heat without "
                "chillers. The site joins this loop to each liquid-cooled "
                "rack's coolant dock; the IR7000 twin is the loop being "
                "commissioned."
            ),
            novice=(
                "The building's water pipes. This is where the heat from "
                "the liquid-cooled racks finally goes. Dell says its "
                "PowerCool CDU C7000 cooling unit can work with building "
                "water as warm as 40 °C, according to Dell's own testing. "
                "Water that warm can often be cooled again without "
                "chillers, the large refrigeration machines many data "
                "centres rely on. The people on site connect these pipes "
                "to the coolant dock of each liquid-cooled rack. The "
                "IR7000 twin in this repo shows a loop like this being "
                "started up and checked."
            ),
            expert=(
                "Facility water, the final heat sink for the liquid-cooled "
                "racks. Dell says the PowerCool CDU C7000 accepts water up "
                "to 40 °C in its own testing, which often allows "
                "chiller-free rejection. Joined at each coolant dock; see "
                "the IR7000 twin for commissioning."
            ),
        ),
    ),
]

_BY_ID = {r.id: r for r in _REGIONS}


def scope_of(source: str, target: str) -> str:
    """``internal`` if both ends sit in one rack; ``site`` if a site service
    meets a dock. Anything else is a connection the drawing does not allow,
    and building it is an error, not a third category."""
    a, b = _BY_ID[source], _BY_ID[target]
    if a.rack is not None and a.rack == b.rack:
        return "internal"
    if a.kind in SITE_KINDS and b.kind == "dock":
        return "site"
    raise ValueError(f"{source} -> {target} crosses a rack boundary outside a dock")


def _conn(source: str, target: str, medium: str) -> Connection:
    return Connection(
        id=f"{medium}:{source}>{target}", source=source, target=target,
        medium=medium, scope=scope_of(source, target),
    )


def _connections() -> list[Connection]:
    out: list[Connection] = []
    for rack in RACKS:
        power_in, uplinks = _rid("power-in", rack), _rid("uplinks", rack)
        irc, shelf = _rid("irc", rack), _rid("shelf", rack)
        liquid = rack in LIQUID_RACKS
        out.append(_conn(power_in, shelf, "power"))
        out.append(_conn(irc, shelf, "management"))
        if liquid:
            cdu = _rid("cdu", rack)
            out.append(_conn(_rid("coolant-in", rack), cdu, "coolant"))
            out.append(_conn(irc, cdu, "management"))
        for dev in device_ids(rack):
            out.append(_conn(shelf, dev, "power"))
            out.append(_conn(dev, uplinks, "data"))
            out.append(_conn(irc, dev, "management"))
            if liquid:
                out.append(_conn(_rid("cdu", rack), dev, "coolant"))
    # The site's work: one landing per service per rack that takes it.
    for rack in RACKS:
        out.append(_conn("site-power", _rid("power-in", rack), "power"))
    for rack in LIQUID_RACKS:
        out.append(_conn("facility-water", _rid("coolant-in", rack), "coolant"))
    for rack in RACKS:
        out.append(_conn("site-network", _rid("uplinks", rack), "data"))
    return out


CONNECTIONS = _connections()
INTERNAL = [c for c in CONNECTIONS if c.scope == "internal"]
SITE = [c for c in CONNECTIONS if c.scope == "site"]

ANATOMY = RackAnatomy(
    id="powerrack",
    name="Dell PowerRack · compute, networking and storage",
    vendor="Dell Technologies",
    form_factor="Factory-integrated rack-scale systems, each with a Dell Integrated Rack Controller",
    generation="Announced at Dell Technologies World, May 18, 2026; compute available then, networking and storage later in 2026 (Dell, via DCD)",
    year=2026,
    width=100,
    height=70,
    overview=L(
        novice=(
            "This picture shows three tall cabinets, called racks, standing "
            "in a data centre, the kind of building that houses the "
            "computers behind AI services. One rack is full of computers "
            "that do the calculating, one is full of network switches that "
            "let those computers talk to each other, and one is full of "
            "storage that holds their data. Dell sells each of them under "
            "the name PowerRack. What is unusual is not what is in them "
            "but where they were put together. Normally a data centre "
            "receives hundreds of separate boxes and spends days or weeks "
            "bolting them into cabinets and connecting thousands of "
            "cables, and every cable is a chance to make a mistake. A "
            "PowerRack is assembled, wired and tested in Dell's factory, "
            "then shipped whole. When it arrives, the building only has to "
            "give it three things: electricity, cooling water and a "
            "network connection. In the picture those three services are "
            "the bands above and below the racks, and they touch each rack "
            "only at a few marked points on its edge. Dell announced "
            "PowerRack in May 2026. The compute rack was on sale then; "
            "Dell said the other two would follow later in 2026."
        ),
        plain=(
            "Dell PowerRack is a family of three racks sold as finished "
            "units: one for compute (liquid-cooled GPU systems), one for "
            "networking (eight PowerSwitch SN6600 switches, more than "
            "800 Tb/s of switching by Dell's figure) and one for Exascale "
            "storage. Each rack is assembled, cabled and tested end to end "
            "in Dell's factory and carries its own Integrated Rack "
            "Controller, a management computer that makes the whole rack "
            "answer as one system. The drawing shows one of each on a "
            "customer's floor, with the site's services outside them: "
            "power and the site network above, facility water below. "
            "Those services meet a rack only at the docks on its edges. "
            "So the work left for the site is a short list: land power, "
            "connect coolant, plug in uplinks. Nothing inside a rack is "
            "cabled on site. Dell announced the family on May 18, 2026; "
            "compute was available then, with networking due in September "
            "2026 and storage in the second half of 2026."
        ),
        standard=(
            "Dell PowerRack, announced at Dell Technologies World on May "
            "18, 2026, is a family of factory-integrated rack-scale "
            "systems: PowerRack for compute (direct liquid-cooled GPU "
            "systems), PowerRack for networking (eight PowerSwitch SN6600 "
            "switches per rack and more than 800 Tb/s of switching, "
            "Dell's figures as reported by DCD) and PowerRack for Exascale "
            "storage. Each rack is managed by the Dell Integrated Rack "
            "Controller (IRC), which makes it behave as one system. The "
            "twin's subject is not what any one rack computes, which the "
            "XE9712, XE8812, SN6000 and Exascale twins already cover, but "
            "where the rack is built. Every connection inside a rack is "
            "made and tested at the factory, so the site's work shrinks "
            "to the services that cross a rack's boundary: power, coolant "
            "and uplinks. The drawing shows one of each rack with the "
            "site's services outside, and a ledger of connections rides "
            "with it: 70 inside the racks, 8 at the docks, and no other "
            "kind. The counter this twin exists for, in-rack connections "
            "made on site, is counted from that ledger and reads zero. "
            "The cost does not vanish; it moves to the factory's "
            "end-to-end test, the longest stage in the trace. "
            "Availability, per DCD's report of Dell's statements: compute "
            "at announcement, networking in September 2026, storage in "
            "the second half of 2026. Tray, node and cable counts are not "
            "published; the drawing's are stand-ins."
        ),
        technical=(
            "PowerRack (DTW, 2026-05-18): factory-integrated compute "
            "(DLC GPU), networking (8x PowerSwitch SN6600, >800 Tb/s per "
            "Dell via DCD; 8 x 102.4 = 819.2 with an unconfirmed "
            "per-switch figure) and Exascale storage racks, each under a "
            "Dell Integrated Rack Controller. Map: three peer racks, site "
            "power and network above, facility water below, docks on rack "
            "edges only. Connection ledger: 70 internal, 8 site (3 power, "
            "2 coolant, 3 data); scope derived from endpoints. Phase "
            "order order, integrate, burnin, ship, position, power, "
            "coolant, uplinks, verify, online. Asserted: "
            "inRackConnectionsMadeOnSite == 0 counted from the ledger; "
            "every internal connection made in a factory phase; factory "
            "burn-in holds the unique max dwell; coolant precedes online. "
            "GA: compute at announcement, networking 2026-09, storage "
            "2H 2026 (Dell). Counts inside racks are stand-ins."
        ),
        expert=(
            "PowerRack: factory-integrated compute, networking (8x SN6600, "
            ">800 Tb/s) and Exascale storage racks under the IRC. Ledger "
            "70 internal / 8 site; in-rack made on site = 0. Cost sits in "
            "factory burn-in. Internal counts are stand-ins."
        ),
    ),
    regions=_REGIONS,
    connections=CONNECTIONS,
    stats=[
        Stat(label="Family", value="PowerRack for compute, for networking, for Exascale storage (Dell)"),
        Stat(label="Networking rack", value="8 PowerSwitch SN6600 switches, more than 800 Tb/s of switching (Dell, via DCD)"),
        Stat(label="Per-switch capacity", value="102.4 Tb/s used in the twin's arithmetic (reseller listing; not confirmed on a Dell spec sheet)"),
        Stat(label="Storage rack", value="For 10+ PB environments; up to 6 TB/s per rack (Dell internal analysis, Lightning file system)"),
        Stat(label="Management", value="Dell Integrated Rack Controller on every rack; new release May 2026 (Dell)"),
        Stat(label="Cooling", value="PowerCool CDU C7000: more than 220 kW in 4U, facility water to 40 °C (Dell)"),
        Stat(label="Factory work", value="Assembled, cabled and tested end to end before shipping (Dell)"),
        Stat(label="Site time", value="Running live workloads within six and a half hours of delivery (Dell's claim, via DCD)"),
        Stat(label="Connections drawn", value="70 inside the racks, 8 at the docks (the drawing's counts; real counts unpublished)"),
        Stat(label="Status", value="Announced May 18, 2026. Compute available then; networking September 2026; storage 2H 2026 (Dell, via DCD)"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell blog — Dell PowerRack Transforms AI Infrastructure with Scalable Compute, Networking and Storage (Alison Biers, May 18, 2026)",
            url="https://www.dell.com/en-us/blog/dell-powerrack-transforms-ai-infrastructure-with-scalable-compute-networking-storage/",
        ),
        SourceLink(
            label="DCD — Dell launches PowerRack, a turnkey compute, storage, and networking solution (May 18, 2026): availability, eight SN6600-L-D switches, more than 800 Tb/s, six and a half hours",
            url="https://www.datacenterdynamics.com/en/news/dell-launches-powerrack-a-turnkey-compute-storage-and-networking-solution-updates-nvidia-ai-factory-platform/",
        ),
        SourceLink(
            label="Techzine — Dell announces AI Factory expansions at Dell Technologies World (May 18, 2026)",
            url="https://www.techzine.eu/news/infrastructure/141423/dell-announces-ai-factory-expansions-at-dell-technologies-world/",
        ),
        SourceLink(
            label="ITPro — Dell PowerRack launches at Dell Technologies World 2026 as a 'turnkey' networking, storage, and compute system for AI",
            url="https://www.itpro.com/infrastructure/servers-and-storage/dell-powerrack-launches-at-dell-technologies-world-2026-as-a-turnkey-networking-storage-and-compute-system-for-ai",
        ),
        SourceLink(
            label="Principled Technologies — Accelerate AI time to value with Dell Services (the study behind Dell's 'just over six hours' footnote; it tested ProDeploy on a four-server build, not a PowerRack)",
            url="https://www.principledtechnologies.com/Dell/ProDeploy-Services-AI-deployment-0526.pdf",
        ),
        SourceLink(
            label="Dell support — Integrated Rack Controller documentation (listed for reference; not opened when this twin was written)",
            url="https://www.dell.com/support/product-details/en-us/product/integrated-rack-controller/resources/manuals",
        ),
    ],
)


# The landing page's prose. It lives here, beside the anatomy overview, so
# the first paragraph a reader meets is leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
DELIVERY_INTRO_TITLE = L(
    novice="What happens between ordering three racks and using them",
    plain="From factory floor to running workloads",
    standard="How a factory-integrated rack reaches production",
    technical="PowerRack delivery: integrate, burn in, ship, land three services",
    expert="PowerRack delivery trace",
)

DELIVERY_INTRO = L(
    novice=(
        "Follow three racks from the day they are ordered to the day they "
        "are doing useful work. The first half of the story happens in "
        "Dell's factory: the machines are bolted into each rack, every "
        "cable inside is plugged in, and each rack is run and tested as a "
        "whole, which is the slowest step of all. Then the racks travel, "
        "still assembled. The second half happens in the customer's "
        "building, and it is short: roll the racks into place, connect "
        "electricity, connect cooling water, plug in the network, check "
        "everything against the factory's test, and start work. Watch the "
        "counter called in-rack connections made on site. It stays at "
        "zero from start to finish, because nobody at the site ever has "
        "to reach inside a rack."
    ),
    plain=(
        "The trace follows one compute rack, one networking rack and one "
        "storage rack from order to production. At the factory, every "
        "device is racked and every connection inside each rack is made, "
        "then each rack is tested end to end as a unit, the longest stage. "
        "The racks ship assembled. On site the work is a short list: "
        "position the racks, land power, connect facility water to the "
        "liquid-cooled racks, plug in uplinks, recheck each rack against "
        "its factory record, and go. The counter to watch is in-rack "
        "connections made on site, which stays at zero."
    ),
    standard=(
        "The trace follows one of each PowerRack from order to production "
        "and keeps a ledger of every connection the drawing stands for. "
        "At the factory, devices are racked and all 70 in-rack "
        "connections are made; then each rack is tested end to end as a "
        "unit, the longest stage in the trace and the place the cost of "
        "integration actually sits. The racks ship assembled. On site the "
        "ledger gains only eight entries, the landings of power, coolant "
        "and uplinks at the racks' docks, before each rack is rechecked "
        "against its factory record and put to work. In-rack connections "
        "made on site is counted from the ledger and reads zero on every "
        "step. Dell's claim is live workloads within six and a half hours "
        "of delivery; the split between site steps here, and every "
        "factory duration, is illustrative. Dell announced the three "
        "racks with different availability dates, so an order of all "
        "three at once is the twin's scenario, not a reported shipment."
    ),
    technical=(
        "Order, factory integration (all 70 internal connections), "
        "end-to-end burn-in (max dwell), ship assembled, position, then "
        "three site landings (power 3, coolant 2, data 3), IRC recheck "
        "against the factory record, online. "
        "inRackConnectionsMadeOnSite == 0 on every step, counted from the "
        "ledger. Site total 6.5 h is Dell's claim; splits and factory "
        "durations illustrative."
    ),
    expert=(
        "Integrate, burn in, ship, position, power, coolant, uplinks, "
        "verify, online. In-rack made on site = 0; 8 site landings; "
        "cost in burn-in."
    ),
)
