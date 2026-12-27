"""A link that did not survive transit (TI-081).

``loose-in-transit`` follows the engine's own trace as far as ``uplinks``.
The recheck then finds one in-rack link of the compute rack down. That rack is
held, the other two go live on the nominal clock, a technician reseats the
cable, the rack is rechecked and it goes live. Every count comes from
``engine.connection_ledger`` with its ``remade`` argument. Pure, like the
engine.

What is not sourced: Dell has not published the on-site acceptance procedure or
what the Integrated Rack Controller compares (searched 2026-12-12, none found),
so the comparison with a factory record is the twin's reading. The reseat time
and the per-link test time are estimates. No failure rate is known and none is
implied.
"""

from __future__ import annotations

from .anatomy import CONNECTIONS, INTERNAL, rack_regions
from .engine import (
    COOLANT_DOCKS,
    IRCS,
    LOCATION,
    POWER_DOCKS,
    SCHEDULE,
    SITE_SERVICES,
    UPLINK_DOCKS,
    connection_ledger,
    simulate,
    switching_tbps,
)
from .anatomy import ANATOMY, SITE
from .leveling import L
from .models import (
    Connection,
    ScenarioClock,
    ScenarioInfo,
    ScenarioResponse,
    ScenarioState,
)
from .viz import VIZ

DEFAULT = "delivery"
LOOSE = "loose-in-transit"

#: The link that is down: compute tray 3's data cable to the patch field. An
#: internal connection from the anatomy's own list.
FAILED_ID = "data:dev3-c>uplinks-c"
FAILED: Connection = next(c for c in CONNECTIONS if c.id == FAILED_ID)
HELD_RACK = "compute"
OTHER_RACKS = ["network", "storage"]

#: Estimates, not published figures.
RESEAT_HOURS = 1.0  # power down the tray, reseat, power up, at the named port
LINK_TEST_HOURS = 0.25  # one link tested by hand

#: The default trace's phases up to ``uplinks``, then the scenario's own.
SCENARIO_LOCATION: dict[str, str] = {
    **{p: w for p, w in LOCATION.items() if p not in ("verify", "online")},
    "verify-fails": "site",
    "two-online": "site",
    "reseat": "site",
    "reverify": "site",
    "online": "site",
}
SCENARIO_PHASES = list(SCENARIO_LOCATION)
REMADE: list[tuple[str, Connection]] = [("reseat", FAILED)]


def _nominal() -> tuple[float, float, float, float]:
    """(uplinks end, verify end, online end, delivery) read from the engine's
    trace: site hours for the first three, and the elapsed hour of delivery."""
    by = {s.phase: s for s in simulate()}
    return (
        by["uplinks"].site_hours,
        by["verify"].site_hours,
        by["online"].site_hours,
        by["online"].elapsed_hours - by["online"].site_hours,
    )


def held_rack_links() -> int:
    """In-rack connections of the held rack, from the anatomy's list."""
    rack = set(rack_regions(HELD_RACK))
    return sum(1 for c in INTERNAL if c.source in rack)


def clocks() -> list[ScenarioClock]:
    """Site hours until the held rack is live, with the record and without."""
    uplinks, verify, online, _ = _nominal()
    recheck = verify - uplinks
    golive = online - verify
    links = held_rack_links()

    def clock(cid: str, label: str, tested: int, what_if: bool) -> ScenarioClock:
        search = tested * LINK_TEST_HOURS
        total = verify + search + RESEAT_HOURS + recheck + golive
        return ScenarioClock(
            id=cid,
            label=label,
            what_if=what_if,
            links_tested=tested,
            search_hours=search,
            site_hours=total,
            hours_over_claim=total - online,
        )

    return [
        clock("record", "With the factory record: the port is named", 0, False),
        clock(
            "no-record",
            f"What-if, no record: all {links} links tested one by one",
            links,
            True,
        ),
    ]


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    site_hours: float,
    delivery: float,
    held: bool,
    online: int,
    failed: bool = False,
    cost: int = 1,
) -> ScenarioState:
    made, at_factory, on_site, in_rack = connection_ledger(
        SCHEDULE, phase, SCENARIO_LOCATION, REMADE
    )
    reached = SCENARIO_PHASES[: SCENARIO_PHASES.index(phase) + 1]
    remade = [c.id for p, c in REMADE if p in reached]
    return ScenarioState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        location=SCENARIO_LOCATION[phase],
        made_connections=made,
        connections_made_at_factory=at_factory,
        connections_made_on_site=on_site,
        in_rack_connections_made_on_site=in_rack,
        site_connections_remaining=len(SITE) - sum(1 for c in SITE if c.id in set(made)),
        racks_validated=3,
        racks_online=online,
        switching_tbps=switching_tbps(online),
        site_hours=site_hours,
        elapsed_hours=delivery + site_hours,
        cycle_cost=cost,
        held_racks=[HELD_RACK] if held else [],
        failed_connections=[FAILED_ID] if failed else [],
        remade_connections=remade,
    )


def trace() -> list[ScenarioState]:
    uplinks, verify, online, delivery = _nominal()
    record, no_record = clocks()
    links = held_rack_links()
    reseated = verify + RESEAT_HOURS
    rechecked = reseated + (verify - uplinks)
    held_live = record.site_hours
    over = record.hours_over_claim

    shared = [
        ScenarioState(**s.model_dump())
        for s in simulate()
        if s.phase not in ("verify", "online")
    ]
    n = len(shared)
    compute = rack_regions(HELD_RACK)
    others = [r for rack in OTHER_RACKS for r in rack_regions(rack)]
    at_fault = ["dev3-c", "uplinks-c", "cabling-c", "irc-c"]
    irc_c = [r for r in IRCS if r in compute]

    return shared + [
        _state(
            step=n,
            phase="verify-fails",
            label="On site: one link inside the compute rack fails the recheck",
            description=L(
                novice=(
                    "Each rack's small management computer compares the rack "
                    "with the report it wrote at the factory. Two racks match. "
                    "The computer rack does not: the data cable from the "
                    "third computer tray to the rack's panel of sockets no "
                    "longer carries a signal. Nobody knows how often this "
                    "happens, and this story does not say it happens often. "
                    "It shows what follows if it does. Because the factory "
                    "report says what was plugged in where, the management "
                    "computer can name the exact socket to look at. The "
                    "computer rack is held back. The other two carry on. "
                    "Dell has not published how this check works, so this "
                    "part is our reading of it."
                ),
                plain=(
                    "Each rack is compared with its factory record. The "
                    "networking and storage racks match. In the compute rack, "
                    "tray 3's data link to the patch field is down, so that "
                    "rack is held. Because the record says what was connected "
                    "where, the fault is a named port rather than a search. "
                    "Dell has not published the on-site procedure; this is "
                    "the twin's reading, and no failure rate is implied."
                ),
                standard=(
                    "The Integrated Rack Controllers compare each rack with "
                    "its burn-in record. Networking and storage match. In "
                    "the compute rack one internal link is down: tray 3's "
                    "data cable to the rack's patch field. The record holds "
                    "what was up, and on which port, before the rack was "
                    "shipped, so the difference is a named port and the "
                    "search takes no time worth counting. The compute rack "
                    "is held; the other two are not waiting for it. That the "
                    "controller compares against a factory record is the "
                    "twin's reading, since Dell has not published the on-site "
                    "acceptance procedure. No failure rate for racks in "
                    "transit is known and none is implied: this is what "
                    "follows if one link does not survive the journey."
                ),
                technical=(
                    "IRC diff fails on data:dev3-c>uplinks-c; compute rack "
                    "held, the other two pass. The record localizes to the "
                    "port. Procedure unpublished (twin's reading); no failure "
                    "rate implied."
                ),
                expert=(
                    "Diff fails on dev3-c uplink; port named from the record. "
                    "Compute held. No rate implied."
                ),
            ),
            active=SITE_SERVICES + at_fault,
            site_hours=verify,
            delivery=delivery,
            held=True,
            online=0,
            failed=True,
            cost=3,
        ),
        _state(
            step=n + 1,
            phase="two-online",
            label="Online: networking and storage, on time; compute held",
            description=L(
                novice=(
                    "Six and a half hours after delivery, the time Dell "
                    "promises, the network rack and the storage rack start "
                    "real work. They do not wait for the computer rack, "
                    "because each rack was built and tested on its own. A "
                    "technician is on the way to the one socket the report "
                    "named. The count of connections made inside a rack on "
                    "site is still zero, because nothing has been touched "
                    "yet."
                ),
                plain=(
                    "At 6.5 hours, Dell's claimed figure, the networking and "
                    "storage racks go live. A fault in one rack does not hold "
                    "the others. The compute rack stays held, with its link "
                    "still down. In-rack work on site still reads zero."
                ),
                standard=(
                    "At site hour 6.5, the nominal clock, the networking and "
                    "storage racks go into production. Each rack was tested "
                    "and rechecked as its own unit, so one rack's fault is "
                    "one rack's delay. The networking rack's 819.2 Tb/s is "
                    "forwarding with no compute rack to feed it yet. The "
                    "compute rack is held with tray 3's link still down, and "
                    "the hero counter still reads zero because no one has "
                    "opened the rack."
                ),
                technical=(
                    "t = 6.5 h: networking and storage live. Compute held, "
                    "link still down. inRackConnectionsMadeOnSite = 0."
                ),
                expert="Two of three live at 6.5 h; compute held; counter still 0.",
            ),
            active=SITE_SERVICES + others,
            site_hours=online,
            delivery=delivery,
            held=True,
            online=len(OTHER_RACKS),
            failed=True,
        ),
        _state(
            step=n + 2,
            phase="reseat",
            label="On site: cable reseated inside the compute rack",
            description=L(
                novice=(
                    "A technician opens the computer rack, pulls the loose "
                    "cable out of the named socket and pushes it firmly back "
                    "in. This is work inside a rack, done in the customer's "
                    "building, so the counter that had read zero now reads "
                    "one. The cable was already counted when it was first "
                    "plugged in at the factory. It is counted a second time "
                    "here as work redone, not as a new cable. The one hour "
                    "shown for this is our estimate."
                ),
                plain=(
                    "A technician reseats tray 3's data cable at the named "
                    "port. It is in-rack work on site, so that counter reads "
                    "one. The link was made at the factory and remade here: "
                    "one connection, two pieces of work. The hour allowed is "
                    "an estimate."
                ),
                standard=(
                    "A technician reseats tray 3's data cable at the port the "
                    "record named. This is the in-rack work the delivery was "
                    "designed not to need, and the ledger counts it: in-rack "
                    "connections made on site reads 1. The drawing still has "
                    "78 connections; 70 were made at the factory and the site "
                    "has now done 9 pieces of connecting, because this link "
                    "counts once as a connection made at the factory and once "
                    "as a remake here. The one hour for the technician to "
                    "power the tray down, reseat and bring it up is an "
                    "estimate."
                ),
                technical=(
                    "Reseat at the named port: remade += "
                    "data:dev3-c>uplinks-c. inRackConnectionsMadeOnSite = 1; "
                    "factory 70, site 9, connections 78. 1 h estimated."
                ),
                expert="One remake: in-rack on site 1; 70 + 9 over 78. 1 h estimate.",
            ),
            active=at_fault,
            site_hours=reseated,
            delivery=delivery,
            held=True,
            online=len(OTHER_RACKS),
            cost=2,
        ),
        _state(
            step=n + 3,
            phase="reverify",
            label="On site: compute rack rechecked, all links up",
            description=L(
                novice=(
                    "The management computer checks the whole computer rack "
                    "again against its factory report, not only the one "
                    "cable, because someone has had their hands inside the "
                    "rack. This time everything matches. The second check is "
                    "given the same hour and a half as the first one, which "
                    "is our estimate."
                ),
                plain=(
                    "The compute rack is compared with its record again, all "
                    "of it, since it has been opened. It matches. The recheck "
                    "is allowed the same 1.5 hours as the first, an estimate."
                ),
                standard=(
                    "The controller repeats the whole comparison for the "
                    "compute rack, not only the reseated port: someone has "
                    "worked inside it. Every link, the inventory and the "
                    "coolant flow match the burn-in record. The recheck is "
                    "given the same 1.5 hours as the first pass, which is an "
                    "assumption; Dell publishes no duration."
                ),
                technical=(
                    "Full rack re-diff passes. Duration taken as the first "
                    "recheck's 1.5 h (assumption)."
                ),
                expert="Full re-diff passes; 1.5 h assumed.",
            ),
            active=compute,
            site_hours=rechecked,
            delivery=delivery,
            held=True,
            online=len(OTHER_RACKS),
            cost=3,
        ),
        _state(
            step=n + 4,
            phase="online",
            label="Online: all three racks, one cable reseated on site",
            description=L(
                novice=(
                    f"The computer rack starts work {held_live:g} hours after "
                    f"delivery. That is {over:g} hours later than the six and "
                    "a half Dell promises. The report from the factory is "
                    "what kept the delay that short. Without it, someone "
                    f"would have had to test the rack's {links} connections "
                    "one at a time, and if the bad one were the last, the "
                    f"rack would have started {no_record.site_hours:g} hours "
                    "after delivery. These times rest on our estimates. One "
                    "connection was made inside a rack on site, so the "
                    "counter ends at one."
                ),
                plain=(
                    f"The compute rack goes live at site hour {held_live:g}, "
                    f"{over:g} hours past Dell's 6.5. With no factory record, "
                    f"testing all {links} in-rack links would put it at "
                    f"{no_record.site_hours:g} hours in the worst case. All "
                    "durations here are estimates. In-rack connections made "
                    "on site ends at 1."
                ),
                standard=(
                    f"The compute rack goes live at site hour {held_live:g}, "
                    f"{over:g} hours over the 6.5 Dell claims for delivery to "
                    "live workloads. The claim is Dell's; the overrun is the "
                    "twin's arithmetic on estimated times. The record is what "
                    "keeps it small. A what-if with no record tests the "
                    f"rack's {links} in-rack links one by one at an estimated "
                    f"{LINK_TEST_HOURS:g} h each, and with the bad one last "
                    f"the rack is live at {no_record.site_hours:g} h, "
                    f"{no_record.hours_over_claim:g} over. The ledger ends "
                    "with 70 made at the factory, 9 pieces of work on site, "
                    "and 1 of those inside a rack."
                ),
                technical=(
                    f"Held rack live at {held_live:g} h (+{over:g} vs Dell's "
                    f"6.5); no-record what-if {no_record.site_hours:g} h "
                    f"({links} links x {LINK_TEST_HOURS:g} h, worst case). "
                    "Times estimated. In-rack on site = 1."
                ),
                expert=(
                    f"Live at {held_live:g} h vs {no_record.site_hours:g} h "
                    "without the record. Estimates. Counter 1."
                ),
            ),
            active=SITE_SERVICES + compute + others + POWER_DOCKS
            + UPLINK_DOCKS + COOLANT_DOCKS + irc_c,
            site_hours=held_live,
            delivery=delivery,
            held=False,
            online=len(OTHER_RACKS) + 1,
        ),
    ]


INTRO_TITLE = "One link did not survive the journey"

INTRO = L(
    novice=(
        "The same delivery, except that one cable inside the computer rack has "
        "stopped working by the time the rack arrives. Watch which racks start "
        "on time, what the counter for work inside a rack does, and how late "
        "the held rack is. Nobody knows how often this happens, and we are not "
        "saying it happens often."
    ),
    standard=(
        "The same delivery, with one in-rack link of the compute rack down on "
        "arrival. The other two racks go live on time; the compute rack is "
        "reseated, rechecked and goes live late. No failure rate for racks in "
        "transit is known and none is implied, Dell has not published the "
        "on-site procedure, and the reseat and test times are estimates."
    ),
    expert=(
        "One internal link down on arrival. No rate implied; procedure "
        "unpublished; times estimated."
    ),
)

CLOCK_NOTE = L(
    novice=(
        "Both times are worked out from our own guesses about how long each "
        "job takes. Only the six and a half hours is Dell's figure. The second "
        "time is an imagined case where nobody has the factory report, and the "
        "bad cable is the last one tried. With luck it would be found sooner."
    ),
    standard=(
        "Reseat 1 h, recheck 1.5 h, go-live 0.5 h and 0.25 h per link tested "
        "are estimates; only the 6.5 h is Dell's claim. The no-record row is a "
        "what-if in the worst case, with the failed link tested last."
    ),
    expert=(
        "Durations estimated; 6.5 h is Dell's claim. No-record row is the "
        "worst-case what-if."
    ),
)

SCENARIOS: list[ScenarioInfo] = [
    ScenarioInfo(
        id=DEFAULT,
        name="Delivery as planned",
        summary=L(
            novice="Every rack passes its check when it arrives.",
            standard="All three racks pass the on-site recheck.",
            expert="All rechecks pass.",
        ),
    ),
    ScenarioInfo(
        id=LOOSE,
        name="A link loose in transit",
        summary=L(
            novice=(
                "One cable inside the computer rack fails the check on arrival "
                "and has to be pushed back in. How often this happens is not "
                "known."
            ),
            standard=(
                "One in-rack link fails the recheck and is reseated on site. "
                "No failure rate is known and none is implied."
            ),
            expert="One failed internal link, reseated. No rate implied.",
        ),
    ),
]


def response() -> ScenarioResponse:
    tray = next(r for r in ANATOMY.regions if r.id == FAILED.source)
    return ScenarioResponse(
        scenario=LOOSE,
        trace=trace(),
        viz=VIZ,
        intro_title=INTRO_TITLE,
        intro=INTRO,
        failed_link_label=f"{tray.label}, data link to the rack's patch field",
        claim_hours=_nominal()[2],
        clocks=clocks(),
        clock_note=CLOCK_NOTE,
    )


SCENARIO_RESPONSES = {LOOSE: response}
