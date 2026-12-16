"""Pure delivery engine for Dell PowerRack.

``simulate()`` returns the deterministic trace of three factory-integrated
racks (compute, networking, Exascale storage) from order to production.
Same purity rule as every other twin in this repo: no FastAPI, no IO, no
timers, no randomness. The frontend owns the playback clock, and each
``DeliveryState`` is plain data the renderer consumes. ``cycle_cost`` marks
the long stage (the factory's end-to-end test) so the UI dwells on it.

The one idea is where the work happens, and the engine does not assert it,
it counts it. ``SCHEDULE`` says which connections of the anatomy's ledger
are made in which phase, ``LOCATION`` says where the racks are in each
phase, and ``connection_ledger()`` walks the two to count what was made at
the factory, what was made on site, and how many of the latter were inside
a rack. That last number is zero because of how the schedule is written,
and a different schedule gives a different number (tests check both).

Durations are illustrative. The one sourced time is Dell's claim, reported
by DCD, that a production-ready PowerRack runs live workloads within six
and a half hours of delivery; the site steps here sum to that and their
split is the twin's. Factory durations are not published.
"""

from __future__ import annotations

from typing import Sequence

from .anatomy import (
    CONNECTIONS,
    RACKS,
    SITE,
    SWITCH_TBPS,
    SWITCHES_PER_RACK,
    device_ids,
    rack_regions,
)
from .leveling import L
from .models import Connection, DeliveryState

#: Where the racks are in each phase.
LOCATION: dict[str, str] = {
    "order": "factory",
    "integrate": "factory",
    "burnin": "factory",
    "ship": "transit",
    "position": "site",
    "power": "site",
    "coolant": "site",
    "uplinks": "site",
    "verify": "site",
    "online": "site",
}

PHASES = list(LOCATION)


def _made_in(phase: str, c: Connection) -> bool:
    """The schedule rule: which phase makes which connection."""
    if c.scope == "internal":
        return phase == "integrate"
    return {"power": "power", "coolant": "coolant", "data": "uplinks"}.get(c.medium) == phase


#: phase -> the connections made in it. Every connection appears once.
SCHEDULE: dict[str, list[Connection]] = {
    phase: [c for c in CONNECTIONS if _made_in(phase, c)] for phase in PHASES
}


def connection_ledger(
    schedule: dict[str, list[Connection]],
    upto: str,
    location: dict[str, str] = LOCATION,
    remade: Sequence[tuple[str, Connection]] = (),
) -> tuple[list[str], int, int, int]:
    """Walk ``schedule`` through phase ``upto`` and count.

    Returns ``(made_ids, at_factory, on_site, in_rack_on_site)``. A
    connection counts where the racks were when it was made. The last
    figure is the hero: internal connections made while the racks were at
    the customer's site.

    ``remade`` lists connections unmade and made again, each with the phase
    it happened in. A remake is work, so it counts where the racks were and,
    if internal, toward the hero figure; it is not a new connection, so it
    adds nothing to ``made_ids``. The walk covers the phases of
    ``location``, in order (a scenario passes its own)."""
    made: list[str] = []
    at_factory = on_site = in_rack_on_site = 0
    for phase in location:
        worked = [(c, True) for c in schedule.get(phase, [])]
        worked += [(c, False) for p, c in remade if p == phase]
        for c, new in worked:
            if new:
                made.append(c.id)
            if location[phase] == "site":
                on_site += 1
                if c.scope == "internal":
                    in_rack_on_site += 1
            else:
                at_factory += 1
        if phase == upto:
            break
    return made, at_factory, on_site, in_rack_on_site


def switching_tbps(racks_online: int) -> float:
    """Switching capacity online: the networking rack's eight switches,
    once the racks are online."""
    return round(SWITCHES_PER_RACK * SWITCH_TBPS, 1) if racks_online else 0.0


def _per_rack(name: str) -> list[str]:
    """Region ids whose name starts with ``name`` in every rack that has one."""
    return [rid for rack in RACKS for rid in rack_regions(rack) if rid.startswith(name)]


DEVICES = [d for rack in RACKS for d in device_ids(rack)]
IRCS = _per_rack("irc-")
SHELVES = _per_rack("shelf-")
CABLING = _per_rack("cabling-")
CDUS = _per_rack("cdu-")
AIR = _per_rack("air-")
POWER_DOCKS = _per_rack("power-in-")
UPLINK_DOCKS = _per_rack("uplinks-")
COOLANT_DOCKS = _per_rack("coolant-in-")
EVERY_RACK_REGION = [rid for rack in RACKS for rid in rack_regions(rack)]
SITE_SERVICES = ["site-power", "site-network", "facility-water"]


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    elapsed: float,
    site_hours: float = 0.0,
    validated: bool = False,
    online: bool = False,
    cost: int = 1,
) -> DeliveryState:
    made, at_factory, on_site, in_rack_on_site = connection_ledger(SCHEDULE, phase)
    racks_online = len(RACKS) if online else 0
    return DeliveryState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        location=LOCATION[phase],
        made_connections=made,
        connections_made_at_factory=at_factory,
        connections_made_on_site=on_site,
        in_rack_connections_made_on_site=in_rack_on_site,
        site_connections_remaining=len(SITE) - on_site,
        racks_validated=len(RACKS) if validated else 0,
        racks_online=racks_online,
        switching_tbps=switching_tbps(racks_online),
        site_hours=site_hours,
        elapsed_hours=elapsed,
        cycle_cost=cost,
    )


# Illustrative clock, in hours since the order was fixed. Factory and
# transit durations are not published. The site steps sum to 6.5 h, Dell's
# claim for delivery to live workloads; the split is the twin's.
_T_INTEGRATE = 40.0
_T_BURNIN = 112.0
_T_SHIP = 280.0
_T_DELIVERED = _T_SHIP


def simulate() -> list[DeliveryState]:
    """Three racks from order to production, as pure data."""
    return [
        _state(
            step=0,
            phase="order",
            label="Ordered: three racks, nothing built",
            description=L(
                novice=(
                    "A customer has ordered three racks from Dell: one full "
                    "of computers, one full of network switches, one full "
                    "of storage. Nothing has been built yet. The picture "
                    "shows where they will end up, standing in the "
                    "customer's building between the electricity and "
                    "network lines above and the cooling water below. Every "
                    "counter reads zero. One thing to know before we "
                    "start: when Dell announced these racks in May 2026, "
                    "only the computer rack was on sale, and Dell said the "
                    "other two would follow later that year. So an order "
                    "for all three at once is an example made up for this "
                    "model, not a delivery anyone has reported."
                ),
                plain=(
                    "The order is fixed: one PowerRack for compute, one for "
                    "networking, one for Exascale storage. Nothing is "
                    "built, so every counter is zero. The drawing shows the "
                    "racks where they will stand, between the site's power "
                    "and network above and facility water below. Dell "
                    "announced the family in May 2026 with compute "
                    "available first and the other two later in 2026, so "
                    "ordering all three together is this model's scenario, "
                    "not a reported shipment."
                ),
                standard=(
                    "The configuration is fixed: one PowerRack for compute, "
                    "one for networking and one for Exascale storage. "
                    "Nothing is built and the connection ledger is empty: "
                    "none of the 70 in-rack connections exists, and none "
                    "of the eight service landings. The drawing shows the "
                    "destination, three racks between the site's power and "
                    "network above and facility water below. Dell announced "
                    "the family on May 18, 2026 with staggered "
                    "availability (compute then, networking in September "
                    "2026, storage in the second half of 2026, per DCD), so "
                    "an order of all three together is the twin's scenario "
                    "and not a reported shipment. Every duration that "
                    "follows is illustrative except one total, which is "
                    "Dell's claim."
                ),
                technical=(
                    "Configuration frozen for one compute, one networking, "
                    "one Exascale storage rack. Ledger empty: 0 of 70 "
                    "internal, 0 of 8 site. Staggered GA (compute at "
                    "announcement, networking 2026-09, storage 2H 2026 per "
                    "Dell via DCD) makes the three-rack order a scenario. "
                    "Durations illustrative."
                ),
                expert=(
                    "Order frozen, ledger 0/70 internal, 0/8 site. "
                    "Three-rack order is a scenario; GA is staggered."
                ),
            ),
            active=[],
            elapsed=0.0,
        ),
        _state(
            step=1,
            phase="integrate",
            label="Factory: every in-rack connection made",
            description=L(
                novice=(
                    "In Dell's factory, each rack is put together. The "
                    "machines are bolted in. Each one is clipped onto the "
                    "rack's power bar, plugged into the rack's network "
                    "panel, wired to the rack's small management computer, "
                    "and, in the two racks cooled by liquid, joined to the "
                    "rack's cooling pipes. In this picture that adds up to "
                    "70 connections, and the counter for connections made "
                    "at the factory jumps to 70. A real rack has hundreds "
                    "or thousands of cables; Dell has not published the "
                    "number, so 70 is just what this drawing shows. The "
                    "point is where the work is done: by people who build "
                    "the same rack every day, at a bench built for it, "
                    "instead of on a data centre floor."
                ),
                plain=(
                    "At the factory, devices are racked and every "
                    "connection inside each rack is made: each device to "
                    "the busbar for power, to the rack's patch field for "
                    "data, to the Integrated Rack Controller for "
                    "management, and in the liquid-cooled racks to the "
                    "coolant plant. The drawing stands for 70 such "
                    "connections and the factory counter goes to 70. Real "
                    "racks carry far more cables, a number Dell has not "
                    "published. Dell's blog names this work as the days or "
                    "weeks of on-site assembly and wiring a PowerRack "
                    "removes."
                ),
                standard=(
                    "At Dell's factory the devices are racked and every "
                    "connection inside each rack is made: each device onto "
                    "the busbar, each device to the rack's patch field, "
                    "each device's management port to the Integrated Rack "
                    "Controller (IRC), and, in the compute and networking "
                    "racks, each cold plate to the in-rack coolant plant. "
                    "The ledger gains all 70 of the drawing's internal "
                    "connections in this one step, every one of them with "
                    "both ends inside a single rack. That count is a "
                    "stand-in: a real rack carries hundreds or thousands "
                    "of cables and Dell publishes no figure. What is "
                    "sourced is the claim itself. Dell's blog describes "
                    "the networking rack as arriving pre-built with "
                    "networking, power, cabling and cooling engineered "
                    "together, eliminating 'days or weeks' of on-site "
                    "assembly and wiring. The work is not avoided; it is "
                    "done here, by a line that builds the same rack "
                    "repeatedly."
                ),
                technical=(
                    "Factory integration: devices racked; per device, "
                    "busbar clip, data to the patch field, management to "
                    "the IRC, and coolant to the in-rack plant on the two "
                    "liquid racks. Ledger +70 internal (20 compute, 36 "
                    "networking, 14 storage); connectionsMadeAtFactory = "
                    "70. Counts are the drawing's; real cable counts "
                    "unpublished."
                ),
                expert=(
                    "Integrate: +70 internal (20/36/14), all at the "
                    "factory. Drawing's counts; real ones unpublished."
                ),
            ),
            active=EVERY_RACK_REGION,
            elapsed=_T_INTEGRATE,
            cost=4,
        ),
        _state(
            step=2,
            phase="burnin",
            label="Factory: each rack tested end to end",
            description=L(
                novice=(
                    "This is the slowest step in the whole story, and it "
                    "is where the real effort hides. Each finished rack is "
                    "switched on in the factory and run hard as a complete "
                    "machine: power on, cooling liquid flowing, every "
                    "cable carrying traffic, the rack's management "
                    "computer watching all of it. A cable in the wrong "
                    "socket, a leaky pipe joint or a faulty part shows up "
                    "here, where the spare parts and the people who can "
                    "fix it are a few steps away, and not weeks later in "
                    "the customer's building. The rack's management "
                    "computer keeps the results, like a school report that "
                    "travels with the rack. Dell says every rack is tested "
                    "this way before it leaves. Dell does not say how long "
                    "it takes, so the three days shown here are a guess."
                ),
                plain=(
                    "The longest stage. Each rack is powered, cooled and "
                    "exercised as a complete system at the factory: "
                    "devices under load, every in-rack link carrying "
                    "traffic, the coolant loop at pressure, the "
                    "Integrated Rack Controller recording the results. "
                    "Faults found here are fixed beside the spares and "
                    "the people who built the rack. Dell states that each "
                    "rack-scale system is tested end to end before it "
                    "leaves the factory; it does not publish how long "
                    "that takes, so the three days here are illustrative. "
                    "This is where the cost of integration went."
                ),
                standard=(
                    "The longest stage in the trace, and the honest cost "
                    "of a turnkey rack. Each rack is powered, cooled and "
                    "exercised as a complete system: devices under load, "
                    "every one of the in-rack links carrying traffic, the "
                    "liquid racks' internal loops filled, pressure-tested "
                    "and flowing, and the Integrated Rack Controller "
                    "recording what it sees as the rack's reference "
                    "record. Dell states that each rack-scale system "
                    "undergoes end-to-end testing before leaving the "
                    "factory. It does not publish the duration or the "
                    "test plan, so the three days here are illustrative "
                    "and the content of the test is the twin's reading. "
                    "The argument is about where a fault is found. A "
                    "miswired port or a weeping quick disconnect costs "
                    "minutes at a factory bench and days on a data hall "
                    "floor. No connection is made in this step; the "
                    "ledger does not move, and all three racks come out "
                    "validated."
                ),
                technical=(
                    "Max-dwell stage. Each rack run as a unit under load: "
                    "all internal links exercised, liquid loops filled, "
                    "pressure-tested and flowing, IRC captures the "
                    "reference record. Ledger unchanged; racksValidated 0 "
                    "to 3. Dell states end-to-end factory test; duration "
                    "and test plan unpublished (72 h here, illustrative)."
                ),
                expert=(
                    "Max dwell: per-rack end-to-end test under load, IRC "
                    "reference record. Validated 3. Duration unpublished."
                ),
            ),
            active=EVERY_RACK_REGION,
            elapsed=_T_BURNIN,
            validated=True,
            cost=6,
        ),
        _state(
            step=3,
            phase="ship",
            label="Shipped assembled",
            description=L(
                novice=(
                    "The three racks are packed and sent to the customer "
                    "whole, with every machine still bolted in and every "
                    "cable still plugged in. A loaded rack can weigh more "
                    "than a car, so this takes special crates and "
                    "trucks, and the liquid-cooled racks are drained or "
                    "sealed for the trip. Nothing is connected or "
                    "disconnected on the way, so the counters do not "
                    "move. How long the journey takes depends on where "
                    "the customer is; the week shown here is only an "
                    "example."
                ),
                plain=(
                    "The racks travel assembled: devices in place, "
                    "in-rack cabling intact, the factory record held by "
                    "each rack's controller. A populated liquid-cooled "
                    "rack is very heavy, so shipping it whole needs "
                    "purpose-built packaging and handling. No connection "
                    "is made or broken in transit, so the ledger does not "
                    "change. The week of transit is illustrative."
                ),
                standard=(
                    "The racks leave the factory assembled, with devices "
                    "in place, the in-rack cabling untouched and each "
                    "rack's factory record held by its Integrated Rack "
                    "Controller. Shipping a populated rack is its own "
                    "engineering problem (weight, shock, and what to do "
                    "with coolant in the loop), and it is the reason the "
                    "site still rechecks each rack later. Dell has not "
                    "published how PowerRacks are packed or whether "
                    "liquid loops ship filled. The ledger is unchanged in "
                    "transit: 70 made at the factory, none anywhere else. "
                    "The week shown is illustrative."
                ),
                technical=(
                    "Racks ship populated and cabled; IRC carries the "
                    "factory record. Ledger unchanged (70 factory, 0 "
                    "site). Packaging and coolant handling in transit "
                    "unpublished; transit time illustrative."
                ),
                expert=(
                    "Ships populated and cabled. Ledger unchanged. "
                    "Transit handling unpublished."
                ),
            ),
            active=[],
            elapsed=_T_SHIP,
            validated=True,
            cost=2,
        ),
        _state(
            step=4,
            phase="position",
            label="On site: racks rolled into place",
            description=L(
                novice=(
                    "The racks arrive and are rolled to their places on "
                    "the data centre floor. A second clock starts now, "
                    "counting hours since delivery, because Dell makes a "
                    "specific promise about it: working within six and a "
                    "half hours. At this moment nothing is connected. The "
                    "building's electricity, cooling water and network "
                    "lines are ready and waiting, but none of them "
                    "touches a rack yet. Eight connections remain to be "
                    "made, and all eight are at the edges of the racks."
                ),
                plain=(
                    "The racks are uncrated and rolled into position, and "
                    "the site clock starts. The site prepared its side in "
                    "advance: power feeds, facility water and network "
                    "trunks brought to each rack position. Nothing is "
                    "connected yet. Eight service landings remain, all of "
                    "them at docks on the racks' edges. Dell's claim, "
                    "reported by DCD, is live workloads within six and a "
                    "half hours of delivery."
                ),
                standard=(
                    "The racks are uncrated and rolled into position, and "
                    "the site clock starts at delivery. The site has done "
                    "its half beforehand: feeds, facility water and "
                    "trunks brought to each rack position. Nothing is "
                    "connected. The ledger shows what is left: eight "
                    "service landings, every one of them between a site "
                    "service and a dock on a rack's edge, and no in-rack "
                    "work at all. Dell's claim, made by Varun Chhabra and "
                    "reported by DCD, is that a production-ready "
                    "PowerRack can be set up, connected and running live "
                    "workloads within six and a half hours of delivery. "
                    "The site steps in this trace sum to that figure; how "
                    "the hours divide between them is the twin's guess."
                ),
                technical=(
                    "Racks positioned; site clock t = 0 at delivery. Site "
                    "services pre-staged to each position. Remaining: 8 "
                    "site landings (3 power, 2 coolant, 3 data), 0 "
                    "internal. Site total 6.5 h is Dell's claim (DCD); "
                    "per-step split illustrative."
                ),
                expert=(
                    "Positioned, site clock running. 8 landings to make, "
                    "0 internal. 6.5 h total is Dell's claim."
                ),
            ),
            active=EVERY_RACK_REGION,
            elapsed=_T_DELIVERED + 1.5,
            site_hours=1.5,
            validated=True,
        ),
        _state(
            step=5,
            phase="power",
            label="On site: power feeds landed",
            description=L(
                novice=(
                    "An electrician connects the building's electricity "
                    "to each rack, at the socket on the rack's top edge. "
                    "That is three connections, one per rack, and the "
                    "on-site counter goes from zero to three. Inside each "
                    "rack the power already has somewhere to go, because "
                    "the factory wired it. The first thing to wake is "
                    "each rack's small management computer, which starts "
                    "checking that the rack survived its journey. The big "
                    "machines stay off for now: two of these racks are "
                    "cooled by liquid, and they must not get hot before "
                    "the cooling water is connected."
                ),
                plain=(
                    "The site's power feeds are landed at each rack's "
                    "power dock: three landings, and the on-site counter "
                    "reads three. The shelves energize the busbar, and "
                    "each rack's Integrated Rack Controller wakes on "
                    "standby power and begins comparing the rack with "
                    "its factory record. The payload stays off: the "
                    "compute and networking racks are liquid-cooled, and "
                    "their devices do not draw load until facility water "
                    "is connected."
                ),
                standard=(
                    "An electrician lands the site's feeds at each rack's "
                    "power dock. That is three entries in the ledger, the "
                    "first made anywhere but the factory, and each joins "
                    "the site's power to a dock, never to a device. "
                    "Downstream of the dock everything already exists: "
                    "shelves, busbar and every device clip were made at "
                    "the factory. The power shelves energize the busbar "
                    "and each rack's Integrated Rack Controller wakes on "
                    "standby power, inventories the rack and starts "
                    "comparing it with the record it took at burn-in. The "
                    "payload does not power up. In the two liquid-cooled "
                    "racks, load before flow is exactly what the XE9712 "
                    "and XE8812 twins forbid, so the controllers hold the "
                    "devices off until the next step."
                ),
                technical=(
                    "Feeds landed at 3 power docks: ledger +3 site "
                    "(site-power to dock), connectionsMadeOnSite = 3. "
                    "Shelves and busbar energize; IRCs boot on standby, "
                    "inventory, begin diff against the factory record. "
                    "Payload held off pending coolant on the liquid racks."
                ),
                expert=(
                    "+3 site landings (power). IRCs up on standby, "
                    "payload held until flow."
                ),
            ),
            active=["site-power"] + POWER_DOCKS + SHELVES + IRCS,
            elapsed=_T_DELIVERED + 2.5,
            site_hours=2.5,
            validated=True,
        ),
        _state(
            step=6,
            phase="coolant",
            label="On site: facility water joined",
            description=L(
                novice=(
                    "A plumber joins the building's cooling water to the "
                    "two racks that are cooled by liquid: the computer "
                    "rack and the network rack. That is two more "
                    "connections, made at the bottom edge of each rack, "
                    "and the on-site counter reads five. The pipes inside "
                    "each rack, which run to every hot chip, were fitted "
                    "and tested for leaks at the factory, so the plumber "
                    "only joins the building's side. The storage rack has "
                    "no such connection in this picture because it is "
                    "shown cooled by fans, which is an assumption: Dell "
                    "has not said how the storage rack is cooled."
                ),
                plain=(
                    "Facility water is connected at the coolant docks of "
                    "the compute and networking racks: two landings, five "
                    "in total. Each rack's coolant plant starts its pumps "
                    "and the controller confirms flow. The loop inside "
                    "each rack was filled and pressure-tested at the "
                    "factory, so the site joins only the building side. "
                    "The storage rack takes no coolant landing because "
                    "the drawing assumes it is air-cooled; Dell has not "
                    "published how it is cooled."
                ),
                standard=(
                    "Facility water is joined at the coolant docks of the "
                    "two liquid-cooled racks: two more ledger entries, "
                    "five on site so far. The secondary loop inside each "
                    "rack, from the coolant plant to every cold plate, "
                    "was made and leak-tested at the factory; the site "
                    "joins only the facility side. Each in-rack plant "
                    "starts its pumps and the Integrated Rack Controller "
                    "confirms flow before it will release any load, the "
                    "same liquid-before-silicon order the XE9712 and "
                    "XE8812 twins dwell on, shortened here because the "
                    "branch-by-branch verification was done at burn-in. "
                    "Whether a site repeats a full leak check is its own "
                    "policy. The storage rack takes no coolant landing: "
                    "it is drawn air-cooled, which is the drawing's "
                    "assumption, since Dell has not said how PowerRack "
                    "for Exascale storage is cooled."
                ),
                technical=(
                    "Facility water landed at 2 coolant docks (compute, "
                    "networking): ledger +2 site, connectionsMadeOnSite = "
                    "5. In-rack plants start pumps; IRC confirms flow "
                    "before load release. Secondary loops are factory "
                    "work. Storage rack drawn air-cooled (assumption)."
                ),
                expert=(
                    "+2 site landings (coolant). Flow confirmed before "
                    "load. Storage rack air-cooled by assumption."
                ),
            ),
            active=["facility-water", "site-power"] + COOLANT_DOCKS + CDUS
            + POWER_DOCKS + SHELVES + IRCS,
            elapsed=_T_DELIVERED + 3.5,
            site_hours=3.5,
            validated=True,
        ),
        _state(
            step=7,
            phase="uplinks",
            label="On site: uplinks and trunks plugged in",
            description=L(
                novice=(
                    "The last connections are network cables. Each rack "
                    "has a panel on its top edge where bundles of cable "
                    "from the building's network, and from the "
                    "neighbouring racks, plug in. That is three more "
                    "connections, one per rack in this picture, and the "
                    "on-site counter reaches eight, which is all of them. "
                    "Notice what did not happen: nobody ran a cable from "
                    "one machine in the computer rack to one switch in "
                    "the network rack. Racks talk to each other through "
                    "those panels. And the counter for connections made "
                    "inside a rack at the site still reads zero."
                ),
                plain=(
                    "Uplinks and rack-to-rack trunks are plugged in at "
                    "each rack's uplink dock: three landings, eight in "
                    "total, none remaining. Racks reach each other "
                    "through the site network, trunk to patch field, not "
                    "device to device. With this step the site's "
                    "connection work is finished, and it never went "
                    "inside a rack: in-rack connections made on site "
                    "reads zero."
                ),
                standard=(
                    "Uplinks and rack-to-rack trunks are landed at each "
                    "rack's uplink dock: three more entries, eight on "
                    "site in all, and none remaining. This is the step "
                    "where the boundary matters most. In a fabric built "
                    "on site, every compute port is cabled by hand to a "
                    "switch port, and a single swapped pair degrades the "
                    "fabric in ways that are hard to find (the SN6000 "
                    "twin's gray-link scenario is that story). Here each "
                    "device was cabled to its rack's patch field and "
                    "tested at the factory, and the site plugs trunks "
                    "into that field. A real design lands many trunks per "
                    "rack; the drawing counts one landing per rack, and "
                    "the true count depends on the fabric and is not "
                    "published. The ledger now closes: 70 at the factory, "
                    "8 on site, and of those 8 not one inside a rack."
                ),
                technical=(
                    "Trunks landed at 3 uplink docks: ledger +3 site, "
                    "connectionsMadeOnSite = 8, remaining 0. Inter-rack "
                    "paths run dock to site network to dock; no "
                    "device-to-device cabling on site. Ledger closed: 70 "
                    "factory + 8 site = 78; inRackConnectionsMadeOnSite "
                    "= 0. One landing per rack is the drawing's count."
                ),
                expert=(
                    "+3 site landings (data). Ledger closed 70 + 8; "
                    "in-rack on site = 0."
                ),
            ),
            active=["site-network", "site-power", "facility-water"]
            + UPLINK_DOCKS + POWER_DOCKS + COOLANT_DOCKS + IRCS,
            elapsed=_T_DELIVERED + 4.5,
            site_hours=4.5,
            validated=True,
        ),
        _state(
            step=8,
            phase="verify",
            label="On site: each rack rechecked against its factory record",
            description=L(
                novice=(
                    "Before any real work starts, each rack's management "
                    "computer brings its machines up and compares what it "
                    "finds with the report it wrote at the factory. Are "
                    "all the machines there and answering? Is the cooling "
                    "liquid flowing as it did in the test? Does every "
                    "cable inside the rack still carry traffic? A long "
                    "truck journey can shake things loose, so this check "
                    "matters. It is much quicker than the factory test "
                    "because it is not looking for mistakes in how the "
                    "rack was built. It only asks one question: is this "
                    "still the rack that passed?"
                ),
                plain=(
                    "Each rack's Integrated Rack Controller powers up its "
                    "payload and compares the rack with the record taken "
                    "at factory burn-in: inventory, coolant flow, and "
                    "every in-rack link. Shipping can loosen things, so "
                    "the check is necessary, but it is a comparison "
                    "against a known-good record, not a first test, "
                    "which is why it takes hours and not days. This is "
                    "the twin's reading of how the controller is used; "
                    "Dell has not published the on-site procedure."
                ),
                standard=(
                    "With all eight landings made, each rack's Integrated "
                    "Rack Controller releases power to its payload and "
                    "compares the rack against the reference record from "
                    "burn-in: inventory, firmware, coolant flow, every "
                    "in-rack link. Shipping is the one thing that "
                    "happened to the rack since it passed, so this is a "
                    "recheck, not a first test, and that difference is "
                    "the whole saving: the site confirms a known-good "
                    "rack where it would otherwise debug a new one. Dell "
                    "says the controller gives remote orchestration and "
                    "unified visibility across the rack; that it is used "
                    "to diff against a factory record is the twin's "
                    "reading, and Dell has not published the on-site "
                    "acceptance procedure. The ledger does not move. If "
                    "the recheck found a fault inside a rack, fixing it "
                    "would be in-rack work on site and the hero counter "
                    "would no longer read zero; this trace is the path "
                    "where the factory test did its job."
                ),
                technical=(
                    "IRC releases payload power and diffs each rack "
                    "against its burn-in record: inventory, firmware, "
                    "flow, internal links. Recheck, not first test. "
                    "Ledger unchanged. On-site acceptance procedure "
                    "unpublished; the diff is the twin's reading. A "
                    "fault found here would be in-rack site work."
                ),
                expert=(
                    "IRC diff against the burn-in record. Ledger "
                    "unchanged. Procedure is the twin's reading."
                ),
            ),
            active=SITE_SERVICES + EVERY_RACK_REGION,
            elapsed=_T_DELIVERED + 6.0,
            site_hours=6.0,
            validated=True,
            cost=3,
        ),
        _state(
            step=9,
            phase="online",
            label="Online: workloads running, nothing cabled inside a rack on site",
            description=L(
                novice=(
                    "Six and a half hours after the racks were delivered, "
                    "which is the time Dell promises, all three are doing "
                    "real work. Look at the counters. Seventy connections "
                    "were made at the factory. Eight were made here, and "
                    "every one of those eight is on the edge of a rack: "
                    "three for electricity, two for cooling water, three "
                    "for the network. The counter for connections made "
                    "inside a rack at the site reads zero, as it has on "
                    "every step. The network rack's eight switches "
                    "together can move more than 800 terabits of data "
                    "every second, which is Dell's figure. The work of "
                    "building these racks did not disappear. It was done "
                    "earlier, somewhere better suited to it."
                ),
                plain=(
                    "Six and a half hours after delivery (Dell's claim "
                    "for the total), the three racks are running "
                    "workloads. The ledger reads 70 connections made at "
                    "the factory and 8 on site: three power, two coolant, "
                    "three data, all at docks. In-rack connections made "
                    "on site is zero. The networking rack's eight "
                    "switches are online: 8 times 102.4 is 819.2 Tb/s, "
                    "consistent with Dell's 'more than 800 Tb/s', though "
                    "the per-switch figure is not confirmed by Dell. The "
                    "integration effort still exists; it sits in the "
                    "factory stages."
                ),
                standard=(
                    "The racks are in production six and a half hours "
                    "after delivery, the total Dell claims. The ledger is "
                    "the result: 70 connections made at the factory, 8 "
                    "made on site (three power, two coolant, three data), "
                    "every site entry at a dock, and zero in-rack "
                    "connections made on site, counted, on every step of "
                    "the trace. The networking rack's eight SN6600 "
                    "switches are forwarding: eight times 102.4 Tb/s is "
                    "819.2 Tb/s, which agrees with Dell's 'more than "
                    "800 Tb/s', with the caveat that the per-switch "
                    "figure comes from a reseller listing. Two cautions "
                    "about the time. Dell's blog supports 'just over six "
                    "hours' with a Principled Technologies study that "
                    "measured Dell's deployment services on a four-server "
                    "build, not a PowerRack. And the comparison that "
                    "matters is with the stages above: the days of "
                    "integration and test did not vanish, they moved to "
                    "the factory, where they are cheaper and repeatable."
                ),
                technical=(
                    "Online at site t = 6.5 h (Dell's claim; split "
                    "illustrative). Ledger: 70 factory, 8 site (3 power, "
                    "2 coolant, 3 data), inRackConnectionsMadeOnSite = 0 "
                    "on every step. switchingTbps = 8 x 102.4 = 819.2 "
                    "(per-switch figure unconfirmed by Dell; Dell: >800). "
                    "Dell's 'just over six hours' footnote cites a PT "
                    "study of ProDeploy on a four-server build."
                ),
                expert=(
                    "Online at 6.5 h (Dell). 70 factory + 8 site, in-rack "
                    "on site 0. 819.2 Tb/s from 8 switches."
                ),
            ),
            active=SITE_SERVICES + EVERY_RACK_REGION,
            elapsed=_T_DELIVERED + 6.5,
            site_hours=6.5,
            validated=True,
            online=True,
            cost=2,
        ),
    ]
