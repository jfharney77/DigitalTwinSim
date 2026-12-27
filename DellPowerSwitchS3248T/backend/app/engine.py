"""Pure engine for a row managed through one PowerSwitch S3248T-ON.

``simulate()`` returns the deterministic trace of an out-of-band management
switch from dark to service: power on one cord, the second supply, every
management port in the row linking up, the two uplinks reaching the site's
management core, the data fabric failing in one rack while every iDRAC
stays reachable, a supply pulled, and a copper port failing. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers.

The one idea: this network is sized by ports and by what it survives, not
by bandwidth. Dell's port speeds add to 288 Gb/s and the two uplinks alone
carry 200, so the copper side can never fill them; what runs out is the 48
ports. Every counter comes from ``app.budget`` and from what is powered,
linked and failed; nothing is typed in.

``simulate("second-bmc-port")`` is the same story with two management
ports per server. The default trace does not change when it is asked for.

Illustrative here: the racks and what is in them, the order of events, the
fault in the data fabric, which port fails, and every elapsed time. The
supply load is Dell's 212 W maximum over 550 W supplies, a worst case and
not a measurement.
"""

from __future__ import annotations

from .budget import (
    BUFFER_MB,
    BUILD_BY_ID,
    BUILDS,
    COMPARISON_CAPACITY_GBPS,
    COMPARISON_MPPS,
    COPPER_GBPS,
    COPPER_PORTS,
    DEFAULT_BUILD,
    FABRIC_GBPS,
    FIBRE_GBPS,
    FIBRE_PORTS,
    FORWARDING_FIGURES,
    LATENCY_US,
    MAX_BTU_PER_HOUR,
    MAX_WATTS,
    PSU_WATTS,
    UPLINK_GBPS,
    UPLINK_PORTS,
    Build,
    RackMgmt,
    btu_from_watts,
    downlink_gbps,
    endpoints,
    frame_bytes_at,
    min_frame_mpps,
    oversubscription,
    port_sum_gbps,
    ports_spare,
    ports_used,
    psu_load,
    racks_per_switch,
    uplink_gbps,
    watts_from_btu,
)
from .leveling import L
from .models import Arithmetic, BuildRow, ForwardingFigure, OobState, RackRow

PHASES = (
    "off", "power", "redundant", "endpoints", "uplinks",
    "fabric-down", "supply-pull", "port-fail", "steady",
)

#: The map draws three racks; a build may manage fewer.
MAP_RACKS = 3
RACK_IDS = tuple(f"rack-{i}" for i in range(1, MAP_RACKS + 1))
#: Illustrative: the rack whose data-fabric switches stop forwarding.
FABRIC_FAULT_RACK = 2

ILLUSTRATIVE_NOTE = (
    "The racks and what is in them are this twin's illustration and can be "
    "changed in this card; they are not Dell figures. The supply load assumes "
    "Dell's 212 W maximum, a worst case."
)


def rack_rows(rack: RackMgmt) -> list[tuple[str, str, int]]:
    """The kinds of management endpoint in one rack, in port order."""
    rows = [("idrac", "iDRAC", rack.servers)]
    if rack.second_bmc:
        rows.append(("bmc2", "second port", rack.servers))
    rows += [
        ("leaf", "fabric switch", rack.fabric_switches),
        ("pdu", "PDU", rack.pdus),
        ("ctrl", "controller", rack.controllers),
    ]
    return [r for r in rows if r[2] > 0]


def port_of(rack: RackMgmt, rack_index: int, row_id: str, i: int = 0) -> int:
    """The copper port (0-based) of endpoint ``i`` of kind ``row_id`` in
    rack ``rack_index`` (0-based). Racks take ports in order."""
    offset = rack_index * endpoints(rack)
    for rid, _label, count in rack_rows(rack):
        if rid == row_id:
            assert 0 <= i < count
            return offset + i
        offset += count
    raise KeyError(row_id)


def failing_endpoint(rack: RackMgmt) -> tuple[int, str]:
    """Illustrative: the endpoint whose port fails is the first PDU of the
    last rack this switch manages. Returns (rack index, endpoint id)."""
    last = racks_per_switch(rack) - 1
    return last, f"{RACK_IDS[last]}:pdu:0"


def _counters(
    build: Build,
    *,
    supplies: int,
    linked_racks: int,
    uplinks: int,
    fabric_down: bool = False,
    port_failed: bool = False,
    repatched: bool = False,
) -> dict:
    """Every counter of one step, from what is powered, linked and failed."""
    rack = build.rack
    per = endpoints(rack)
    racks = racks_per_switch(rack)
    total = racks * per
    up = supplies > 0
    linked_racks = linked_racks if up else 0
    states = ["free" if up else "off"] * COPPER_PORTS
    for p in range(linked_racks * per):
        states[p] = "linked"
    per_rack = [per if i < linked_racks else 0 for i in range(MAP_RACKS)]
    down_id = None
    if port_failed:
        r, down_id = failing_endpoint(rack)
        states[port_of(rack, r, "pdu")] = "failed"
        if repatched:
            states[total] = "linked"   # the first spare port
            down_id = None
        else:
            per_rack[r] -= 1
    linked = states.count("linked")
    failed = states.count("failed")
    reachable = linked if (up and uplinks > 0) else 0
    idracs = racks * rack.servers
    idracs_linked = linked_racks * rack.servers
    in_service = up and uplinks > 0 and linked_racks == racks
    return dict(
        supplies_on=supplies,
        switch_up=up,
        supply_load_pct=round(100 * psu_load(supplies), 1),
        racks=racks,
        endpoints_per_rack=per,
        endpoints_total=total,
        rack_endpoints_linked=per_rack,
        endpoints_linked=linked,
        endpoints_reachable=reachable,
        idracs_total=idracs,
        idracs_reachable=idracs_linked if reachable else 0,
        idracs_cut_off=(idracs - idracs_linked) if in_service else 0,
        in_band_idracs_cut_off=rack.servers if fabric_down else 0,
        ports_used=linked,
        ports_failed=failed,
        ports_free=COPPER_PORTS - linked - failed,
        port_states=states,
        endpoint_down=down_id,
        uplinks_up=uplinks if up else 0,
        linked_gbps=linked * COPPER_GBPS,
        uplink_gbps=uplink_gbps(uplinks) if up else 0,
        fabric_down=fabric_down,
    )


# --- the arithmetic block ----------------------------------------------------


def build_rows() -> list[BuildRow]:
    return [
        BuildRow(
            id=b.id, name=b.name, endpoints_per_rack=endpoints(b.rack),
            racks=racks_per_switch(b.rack), ports_used=ports_used(b.rack),
            ports_free=ports_spare(b.rack), note=b.note,
        )
        for b in BUILDS
    ]


def arithmetic(build_id: str = DEFAULT_BUILD.id) -> Arithmetic:
    build = BUILD_BY_ID[build_id]
    rack = build.rack
    return Arithmetic(
        build_id=build.id,
        copper_ports=COPPER_PORTS,
        copper_gbps=COPPER_GBPS,
        fibre_ports=FIBRE_PORTS,
        fibre_gbps=FIBRE_GBPS,
        uplink_ports=UPLINK_PORTS,
        uplink_gbps=UPLINK_GBPS,
        port_sum_gbps=port_sum_gbps(),
        fabric_gbps=FABRIC_GBPS,
        comparison_capacity_gbps=COMPARISON_CAPACITY_GBPS,
        min_frame_mpps=round(min_frame_mpps(), 1),
        forwarding_figures=[
            ForwardingFigure(mpps=f.mpps, printed=f.printed, source=f.source)
            for f in FORWARDING_FIGURES
        ],
        comparison_line_rate_frame_bytes=round(frame_bytes_at(COMPARISON_MPPS), 1),
        downlink_gbps=downlink_gbps(),
        uplink_total_gbps=uplink_gbps(),
        down_over_up=oversubscription(),
        buffer_mb=BUFFER_MB,
        latency_us=LATENCY_US,
        max_watts=MAX_WATTS,
        psu_watts=PSU_WATTS,
        load_pct_one_supply=round(100 * psu_load(1), 1),
        load_pct_two_supplies=round(100 * psu_load(2), 1),
        btu_published=MAX_BTU_PER_HOUR,
        btu_from_watts=round(btu_from_watts(), 1),
        watts_from_btu=round(watts_from_btu(), 1),
        rack_rows=[RackRow(id=i, label=lab, count=c) for i, lab, c in rack_rows(rack)],
        second_bmc=rack.second_bmc,
        endpoints_per_rack=endpoints(rack),
        racks=racks_per_switch(rack),
        ports_used=ports_used(rack),
        ports_free=ports_spare(rack),
        builds=build_rows(),
        illustrative_note=ILLUSTRATIVE_NOTE,
    )


ARITHMETIC = arithmetic()

_NET = ["mgmt-core", "uplinks", "switch"]
_PSUS = ["psu-1", "psu-2"]


# --- the trace ---------------------------------------------------------------


def simulate(build_id: str = DEFAULT_BUILD.id) -> list[OobState]:
    """The row from dark to service, then three faults. ``build_id`` picks
    the build (``app.budget.BUILDS``)."""
    build = BUILD_BY_ID[build_id]
    rack = build.rack
    per = endpoints(rack)
    racks = racks_per_switch(rack)
    used = racks * per
    free = COPPER_PORTS - used
    idracs = racks * rack.servers
    srv = rack.servers
    two = rack.second_bmc
    my_racks = list(RACK_IDS[:racks])
    load1 = f"{100 * psu_load(1):.1f}"
    load2 = f"{100 * psu_load(2):.1f}"
    fault_rack = min(FABRIC_FAULT_RACK, racks)
    fr = f"rack {fault_rack}"
    fail_rack, _ = failing_endpoint(rack)
    fail_port = port_of(rack, fail_rack, "pdu") + 1
    spare_port = used + 1
    per_sum = (
        f"{srv} servers with {'two management ports' if two else 'one iDRAC port'} each, "
        f"{rack.fabric_switches} data-fabric switches, {rack.pdus} PDUs and "
        f"{rack.controllers} rack controller"
    )
    second_note_novice = (
        " In this build every server has a second management port as well, "
        "so each server takes two ports on this switch."
        if two else ""
    )
    c = lambda **kw: _counters(build, **kw)  # noqa: E731
    t_fault = 86_400
    states = [
        OobState(
            step=0,
            phase="off",
            label="One management switch for the row, dark",
            description=L(
                novice=(
                    f"Every server has a small second computer inside it "
                    f"that stays on even when the server is off. Dell calls "
                    f"it iDRAC. Staff use it to turn the server on, see its "
                    f"screen and find out what broke, from somewhere else. "
                    f"Each iDRAC has its own network socket, and all those "
                    f"sockets need a switch of their own. This is that "
                    f"switch: a Dell PowerSwitch S3248T-ON, one flat box "
                    f"with 48 ordinary network sockets on the front. Below "
                    f"it are {racks} racks. Each needs {per} of the "
                    f"sockets: {per_sum}.{second_note_novice} Nothing is "
                    f"powered yet. The question this twin asks is what this "
                    f"switch runs out of first, and what it has to survive."
                ),
                plain=(
                    f"One Dell PowerSwitch S3248T-ON, dark. It has 48 copper "
                    f"ports at 1 gigabit per second, four fibre ports at 10 "
                    f"and two at 100 that lead up. Its job is the management "
                    f"network: each server's iDRAC, each data switch's "
                    f"management port, each PDU. The {racks} racks below "
                    f"need {per} ports each ({per_sum}). Those rack counts "
                    f"are an example, not Dell's."
                ),
                standard=(
                    f"One PowerSwitch S3248T-ON, racked and dark: 48 RJ45 "
                    f"ports at 10M/100M/1G, 4 SFP+ at 10G and 2 rear QSFP28 "
                    f"at 100GbE (Dell). It is the out-of-band management "
                    f"switch for {racks} racks. Each rack presents {per} "
                    f"management endpoints: {per_sum}. That is {racks} x "
                    f"{per} = {used} of the 48 copper ports. The rack "
                    f"contents are this twin's illustration and can be "
                    f"changed on the page."
                ),
                technical=(
                    f"S3248T-ON as the OOB switch for {racks} racks: 48 x "
                    f"1GBASE-T, 4 x SFP+, 2 x QSFP28 (Dell). {per} "
                    f"management endpoints per rack ({per_sum}), {used} of "
                    f"48 ports planned. Rack contents are illustrative."
                ),
                expert=f"S3248T-ON OOB, {racks} racks x {per} endpoints = {used}/48. Dark.",
            ),
            active_regions=[],
            elapsed_seconds=0,
            **c(supplies=0, linked_racks=0, uplinks=0),
        ),
        OobState(
            step=1,
            phase="power",
            label="Power on one cord; the switch boots",
            description=L(
                novice=(
                    f"One power cord is plugged in. The switch has room for "
                    f"two power supplies, each able to deliver 550 watts, "
                    f"and for now only one is working. Dell says the whole "
                    f"switch never draws more than {MAX_WATTS} watts. So "
                    f"even at its hungriest, this one supply would be "
                    f"working at {load1} percent of what it can give. The "
                    f"switch starts its software and its sockets wake up. "
                    f"Nothing is plugged into them that answers yet."
                ),
                plain=(
                    f"AC on one cord. One 550 W supply runs the switch, "
                    f"which Dell lists at {MAX_WATTS} W maximum: "
                    f"{load1}% of that supply at the very most. The "
                    f"network operating system boots and the ports come "
                    f"ready."
                ),
                standard=(
                    f"AC is applied to one supply. Dell lists the switch at "
                    f"{MAX_WATTS} W maximum and each hot-swappable supply "
                    f"at {PSU_WATTS} W, so one supply carries the worst "
                    f"case at {MAX_WATTS} / {PSU_WATTS} = {load1}% of its "
                    f"rating, at any input in the 100 to 240 VAC range "
                    f"Dell gives. The network OS boots (Dell offers "
                    f"Enterprise SONiC or SmartFabric OS10). The load "
                    f"figure is the maximum, not a measurement; Dell's "
                    f"page gives no typical draw."
                ),
                technical=(
                    f"One PSU energised: {MAX_WATTS} W max over "
                    f"{PSU_WATTS} W = {load1}% worst case, 100-240 VAC. "
                    f"NOS boots (Enterprise SONiC or OS10). No typical "
                    f"power figure on the page read."
                ),
                expert=f"1 PSU: {MAX_WATTS}/{PSU_WATTS} W = {load1}% worst case. NOS up.",
            ),
            active_regions=["psu-1", "switch"],
            elapsed_seconds=180,
            cycle_cost=3,
            **c(supplies=1, linked_racks=0, uplinks=0),
        ),
        OobState(
            step=2,
            phase="redundant",
            label="The second supply joins",
            description=L(
                novice=(
                    f"The second power supply is plugged in, on a "
                    f"different cord. Now the two share the work, each at "
                    f"about {load2} percent at most, and either one could "
                    f"run the switch by itself. That matters more for this "
                    f"switch than for most. It is the one people reach for "
                    f"when everything else has gone wrong, so it should be "
                    f"the last thing to lose power. Dell's product page "
                    f"sells the second supply as an option that 'adds "
                    f"redundancy'."
                ),
                plain=(
                    f"The second 550 W supply comes on, fed from another "
                    f"circuit. Each now carries at most {load2}% of its "
                    f"rating, and either can run the switch alone. Dell's "
                    f"page lists the second supply as an option; this twin "
                    f"fits it."
                ),
                standard=(
                    f"The second supply joins on a separate feed. Shared "
                    f"evenly, Dell's {MAX_WATTS} W maximum is "
                    f"{MAX_WATTS // 2} W per supply, {load2}% of "
                    f"{PSU_WATTS} W; alone, {load1}%. "
                    f"So 1+1 redundancy holds with room at any input "
                    f"voltage Dell lists. Dell's product page lists both "
                    f"550 W supplies under optional power supplies, each "
                    f"as one that 'adds redundancy'; Dell's blog describes "
                    f"dual hot-swappable supplies. Even sharing is assumed."
                ),
                technical=(
                    f"1+1: {MAX_WATTS} W max is {load2}% per PSU shared, "
                    f"{load1}% on one. Product page lists the redundant "
                    f"PSU as optional; blog says dual. Even load sharing "
                    f"assumed."
                ),
                expert=f"1+1 PSU: {load2}% each shared, {load1}% single. Second PSU is an option.",
            ),
            active_regions=[*_PSUS, "switch"],
            elapsed_seconds=240,
            **c(supplies=2, linked_racks=0, uplinks=0),
        ),
        OobState(
            step=3,
            phase="endpoints",
            label=f"{used} management ports link up; {free} are left",
            description=L(
                novice=(
                    f"The cables from the racks are connected, one rack at "
                    f"a time. Each rack brings {per} cables, and {racks} "
                    f"racks make {used}. The switch has 48 sockets, so "
                    f"{free} are left over, which is not enough for "
                    f"another rack. Each of these cables carries very "
                    f"little: a login screen, a temperature reading, now "
                    f"and then a software update. So the switch is nowhere "
                    f"near busy. It is nearly out of sockets instead. That "
                    f"is the thing to notice about a management switch: "
                    f"you count its sockets, not its speed. The equipment "
                    f"is linked to the switch, but the switch is not yet "
                    f"linked to anything above it."
                ),
                plain=(
                    f"Each rack's {per} management cables link up: "
                    f"{racks} x {per} = {used} of 48 copper ports, {free} "
                    f"free. A fourth rack would not fit. The ports are "
                    f"what runs out; the traffic on them is small. Nothing "
                    f"above the switch is connected yet, so the endpoints "
                    f"are linked but not reachable from outside the row."
                ),
                standard=(
                    f"The copper ports link rack by rack: {racks} x {per} "
                    f"= {used} of 48, {free} spare. One more rack needs "
                    f"{per} and does not fit, so the port count binds "
                    f"first. Bandwidth does not: {used} ports at 1 Gb/s "
                    f"could offer {used} Gb/s at the very most, against "
                    f"{uplink_gbps()} Gb/s of uplink. The uplinks are not "
                    f"up yet, so endpoints reachable from the management "
                    f"core is still 0."
                ),
                technical=(
                    f"{used}/48 1G ports linked ({racks} x {per}), {free} "
                    f"spare; a further rack ({per}) does not fit. Offered "
                    f"load is bounded at {used}G against {uplink_gbps()}G "
                    f"of uplink. Uplinks down: 0 reachable from the core."
                ),
                expert=f"{used}/48 linked, {free} spare; uplinks down, 0 reachable.",
            ),
            active_regions=["switch", *my_racks],
            elapsed_seconds=3_600,
            cycle_cost=4,
            **c(supplies=2, linked_racks=racks, uplinks=0),
        ),
        OobState(
            step=4,
            phase="uplinks",
            label="Both 100 GbE uplinks reach the management core",
            description=L(
                novice=(
                    f"The switch's two fast sockets, which are on its "
                    f"back, are now connected to the site's central "
                    f"management network. Staff anywhere on site can reach "
                    f"all {used} pieces of equipment, including all "
                    f"{idracs} iDRACs. Each of the two upward links "
                    f"carries 100 gigabits per second. All 48 front "
                    f"sockets together could only ever send 48. So the way "
                    f"up is about four times wider than everything below "
                    f"it put together. There are two upward links so that "
                    f"one can fail, not because one would be too slow."
                ),
                plain=(
                    f"Both 100-gigabit uplinks come up to the site's "
                    f"management core. All {used} endpoints are reachable, "
                    f"{idracs} of them iDRACs. The 48 copper ports add to "
                    f"48 Gb/s and the uplinks to {uplink_gbps()}, so the "
                    f"uplinks can never be the limit. The second uplink "
                    f"is there for survival."
                ),
                standard=(
                    f"Both rear QSFP28 uplinks link to the management "
                    f"core: endpoints reachable {used} of {used}, iDRACs "
                    f"{idracs} of {idracs}. Copper to uplink is 48 x 1 = "
                    f"{downlink_gbps()} Gb/s against 2 x 100 = "
                    f"{uplink_gbps()} Gb/s, {oversubscription():.2f}:1, "
                    f"so the copper side is undersubscribed about four to "
                    f"one and one uplink alone still exceeds it. Dell's "
                    f"port speeds add to 48 + 40 + 200 = "
                    f"{port_sum_gbps()} Gb/s, and twice that is the "
                    f"{FABRIC_GBPS} Gb/s full-duplex fabric capacity on "
                    f"Dell's product page."
                ),
                technical=(
                    f"2 x 100G uplinks up: {used}/{used} endpoints "
                    f"reachable. {downlink_gbps()}G of copper against "
                    f"{uplink_gbps()}G of uplink = "
                    f"{oversubscription():.2f}:1. Port sum "
                    f"{port_sum_gbps()}G, x2 = Dell's {FABRIC_GBPS}G "
                    f"full duplex."
                ),
                expert=(
                    f"Uplinks 2 x 100G: {used}/{used} reachable; "
                    f"{downlink_gbps()}G/{uplink_gbps()}G = "
                    f"{oversubscription():.2f}."
                ),
            ),
            active_regions=[*_NET, *my_racks],
            elapsed_seconds=4_200,
            **c(supplies=2, linked_racks=racks, uplinks=2),
        ),
        OobState(
            step=5,
            phase="fabric-down",
            label=f"The data fabric stops in {fr}; every iDRAC still answers",
            description=L(
                novice=(
                    f"A day later, a mistaken change stops the two big "
                    f"data switches in {fr} from passing traffic. The "
                    f"{srv} servers there are cut off from the main "
                    f"network. This is the moment the management network "
                    f"exists for. It is a separate set of cables to a "
                    f"separate switch, so it is not affected. All "
                    f"{idracs} iDRACs still answer, and so do the "
                    f"management sockets of the two broken data switches, "
                    f"which is how someone will log in and undo the "
                    f"change. If the iDRACs had shared the servers' main "
                    f"network cables instead, the {srv} in {fr} would "
                    f"have gone silent together with the servers."
                ),
                plain=(
                    f"A bad change takes {fr}'s two data-fabric switches "
                    f"out of forwarding. The management network is "
                    f"separate, so nothing on it changes: {used} of "
                    f"{used} endpoints reachable, {idracs} of {idracs} "
                    f"iDRACs. The failed switches are fixed through their "
                    f"own management ports, which are on this switch. "
                    f"Managed in-band over the data fabric, {srv} iDRACs "
                    f"would be cut off."
                ),
                standard=(
                    f"A configuration change takes both data-fabric "
                    f"switches in {fr} out of forwarding. Endpoints "
                    f"reachable stays {used} of {used} and iDRACs cut off "
                    f"stays 0, because no management frame crosses the "
                    f"data fabric: each iDRAC's dedicated port, and each "
                    f"data switch's own management port, lands on the "
                    f"S3248T-ON. The repair is made through those two "
                    f"management ports. The counterfactual column is the "
                    f"same row with iDRACs reached in-band through the "
                    f"servers' data ports: {srv} cut off in {fr}. The "
                    f"fault and its timing are illustrative."
                ),
                technical=(
                    f"Both leaves in {fr} stop forwarding after a bad "
                    f"push. OOB is a disjoint network: {used}/{used} "
                    f"reachable, 0 iDRACs lost; the leaves are recovered "
                    f"over their management ports. In-band (shared LOM "
                    f"over the fabric): {srv} iDRACs lost."
                ),
                expert=f"Fabric down in {fr}: OOB {used}/{used}, 0 lost; in-band {srv} lost.",
            ),
            active_regions=[*_NET, *my_racks, "data-fabric"],
            elapsed_seconds=t_fault,
            cycle_cost=6,
            **c(supplies=2, linked_racks=racks, uplinks=2, fabric_down=True),
        ),
        OobState(
            step=6,
            phase="supply-pull",
            label=f"One supply is pulled; the other carries the switch at {load1}%",
            description=L(
                novice=(
                    f"The data switches are fixed. Later, a technician "
                    f"pulls one of the management switch's two power "
                    f"supplies to replace it. The other takes the whole "
                    f"load without a pause. Even if the switch were "
                    f"drawing its full {MAX_WATTS} watts, that is "
                    f"{load1} percent of what one supply can give. "
                    f"Nothing below notices: all {used} cables stay "
                    f"connected and every iDRAC answers."
                ),
                plain=(
                    f"The fabric is back. One of the two supplies is "
                    f"pulled for replacement, and the other runs the "
                    f"switch alone: {MAX_WATTS} W maximum on a 550 W "
                    f"supply, {load1}%. No port drops."
                ),
                standard=(
                    f"With the data fabric restored, one supply is "
                    f"hot-swapped out. The remaining {PSU_WATTS} W supply "
                    f"carries the switch: at Dell's {MAX_WATTS} W maximum "
                    f"that is {load1}% of its rating, so there is no "
                    f"input voltage in Dell's 100 to 240 VAC range at "
                    f"which one supply is short. Endpoints reachable "
                    f"stays {used}."
                ),
                technical=(
                    f"PSU hot-swap: single {PSU_WATTS} W supply at "
                    f"{load1}% worst case ({MAX_WATTS} W max). No port "
                    f"flaps; {used}/{used} reachable."
                ),
                expert=f"1 PSU out: {load1}% on the survivor, {used}/{used} reachable.",
            ),
            active_regions=["psu-2", *_NET, *my_racks],
            elapsed_seconds=t_fault + 7_200,
            **c(supplies=1, linked_racks=racks, uplinks=2),
        ),
        OobState(
            step=7,
            phase="port-fail",
            label=f"Copper port {fail_port} fails; one PDU goes dark",
            description=L(
                novice=(
                    f"The supply has been replaced. Then one front socket "
                    f"on the switch stops working: number {fail_port}, "
                    f"which leads to a power strip in rack {fail_rack + 1}. "
                    f"That one piece of equipment can no longer be reached, "
                    f"so the count drops to {used - 1} of {used}. Every "
                    f"iDRAC still answers. This is the one failure the "
                    f"second supply and the second upward link cannot "
                    f"hide, because each piece of equipment has only one "
                    f"cable to this switch. What helps is having sockets "
                    f"left over. There are {free}."
                ),
                plain=(
                    f"Both supplies are back. Copper port {fail_port} "
                    f"fails, and the PDU in rack {fail_rack + 1} cabled "
                    f"to it drops off the management network: "
                    f"{used - 1} of {used} reachable. All {idracs} iDRACs "
                    f"are fine. Each endpoint has a single cable, so a "
                    f"port failure does cut one off until the cable is "
                    f"moved to one of the {free} free ports."
                ),
                standard=(
                    f"Both supplies are in again. RJ45 port {fail_port} "
                    f"fails. Its endpoint, a rack PDU's network card in "
                    f"rack {fail_rack + 1}, loses link: endpoints "
                    f"reachable {used - 1} of {used}, iDRACs still "
                    f"{idracs} of {idracs}. Ports are now {used - 1} in "
                    f"use, 1 failed and {free} free, which still add to "
                    f"48. A management endpoint is single-homed, so "
                    f"redundant supplies and uplinks do nothing for it; "
                    f"the spare ports are what a port failure is paid "
                    f"from."
                ),
                technical=(
                    f"Port {fail_port} fails; a single-homed PDU NIC in "
                    f"rack {fail_rack + 1} drops. {used - 1}/{used} "
                    f"reachable, iDRACs {idracs}/{idracs}. {used - 1} "
                    f"used + 1 failed + {free} free = 48."
                ),
                expert=f"Port {fail_port} dead: {used - 1}/{used} reachable, {free} spare.",
            ),
            active_regions=["switch", RACK_IDS[fail_rack]],
            elapsed_seconds=t_fault + 90_000,
            **c(supplies=2, linked_racks=racks, uplinks=2, port_failed=True),
        ),
        OobState(
            step=8,
            phase="steady",
            label=f"The cable moves to spare port {spare_port}; {free - 1} left",
            description=L(
                novice=(
                    f"A technician moves the cable from the dead socket "
                    f"to a free one, number {spare_port}. All {used} "
                    f"pieces of equipment can be reached again. The "
                    f"switch now has {free - 1} sockets left instead of "
                    f"{free}, and one that will never work again. Look "
                    f"back over the story. The switch was never short of "
                    f"speed or of power. What it was short of, from the "
                    f"day it was cabled, was sockets, and each fault "
                    f"since has been about whether it stayed reachable."
                ),
                plain=(
                    f"The PDU's cable is moved to free port "
                    f"{spare_port}. Reachable is {used} of {used} again, "
                    f"with {free - 1} ports free and one failed. Across "
                    f"the whole trace the uplinks stayed far wider than "
                    f"the copper below them, and one supply was always "
                    f"enough. The spare ports were the only budget that "
                    f"got spent."
                ),
                standard=(
                    f"The endpoint is re-patched to port {spare_port}: "
                    f"endpoints reachable {used} of {used}, ports "
                    f"{used} in use, 1 failed, {free - 1} free. Across "
                    f"the trace the uplinks carried at most {used} Gb/s "
                    f"of possible copper traffic on {uplink_gbps()} Gb/s, "
                    f"one supply never passed {load1}% of its rating, and "
                    f"no iDRAC was cut off, including while the data "
                    f"fabric was down. The spare ports were the only "
                    f"budget that got spent."
                ),
                technical=(
                    f"Re-patched to port {spare_port}: {used}/{used} "
                    f"reachable; {used} used + 1 failed + {free - 1} "
                    f"free. Uplink headroom and PSU headroom untouched "
                    f"throughout; spares went from {free} to {free - 1}."
                ),
                expert=f"Re-patched: {used}/{used}, spares {free} -> {free - 1}.",
            ),
            active_regions=[*_NET, *_PSUS, *my_racks],
            elapsed_seconds=t_fault + 91_800,
            **c(supplies=2, linked_racks=racks, uplinks=2, port_failed=True, repatched=True),
        ),
    ]
    assert [s.phase for s in states] == list(PHASES)
    return states
