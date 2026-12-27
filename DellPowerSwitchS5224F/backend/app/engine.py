"""Pure engine for a rack on PowerSwitch S5224F-ON top-of-rack switches.

``simulate()`` returns the deterministic trace of two 1U switches from dark
to one VLT pair serving a 24-server rack, then one switch reloading for an
upgrade while the other carries every server. Same purity rule as every
other twin in this repo: no FastAPI, no IO, no timers.

The one idea is arithmetic a reader can do from the faceplate. 24 SFP28
ports at 25 GbE is 600 Gb/s down; four QSFP28 ports at 100 GbE is 400 Gb/s
up; one switch alone is 1.5:1. There are only four uplink ports, so every
port the pair link takes is a quarter of that switch's way out: two of them
and each switch is 3:1. Every counter comes from ``app.budget`` and from
which switches are forwarding; nothing is typed in.

The other builds (``simulate(build_id)``) are the same story with the pair
link on one 100 GbE port, on two 25 GbE server ports, or with no second
switch at all. The default trace does not change when one is asked for.

Sourced, quoted and illustrative figures are split in ``app/budget.py`` and
the README. Illustrative here: the 24-server rack, the install order, the
upgrade, and every elapsed time.
"""

from __future__ import annotations

from .budget import (
    BUFFER_MB,
    BUILD_BY_ID,
    BUILDS,
    DEFAULT_BUILD,
    FORWARDING_FIGURES,
    LATENCY_NS,
    PUBLISHED_CAPACITY_GBPS,
    QSFP28_GBPS,
    QSFP28_PORTS,
    SFP28_GBPS,
    SFP28_PORTS,
    Build,
    buffer_per_port_mb,
    buffer_per_port_ms,
    build_budget,
    burst_fill_us,
    line_rate_mpps,
    oversub,
    port_sum_gbps,
    power_band,
    reload_budget,
)
from .leveling import L
from .models import (
    Arithmetic,
    BuildRow,
    FabricState,
    ForwardingFigure,
    PowerBand,
)

SWITCH_A = "switch-a"
SWITCH_B = "switch-b"
SWITCHES = (SWITCH_A, SWITCH_B)
#: Illustrative: a full rack, one server per SFP28 port.
RACK_SERVERS = SFP28_PORTS
SERVER_IDS = tuple(f"server-{i:02d}" for i in range(1, RACK_SERVERS + 1))

PAIR_PHASES = (
    "off", "power", "nos", "ports", "vlt", "serve", "stage", "reload", "rejoin", "steady",
)
SINGLE_PHASES = ("off", "power", "nos", "ports", "serve", "stage", "reload", "steady")

POWER_PROVENANCE = (
    "Dell S5200-ON specification sheet as quoted in the DCI-392 spec (read by its "
    "author on 2026-12-17). The sheet refused this project's request on 2026-12-18 "
    "(HTTP 403), so these are quoted, not re-read."
)


def phases_of(build: Build) -> tuple[str, ...]:
    return PAIR_PHASES if build.pair else SINGLE_PHASES


def ratio_text(ratio: float) -> str:
    """1.5 -> "1.5", 3.0 -> "3", 1.375 -> "1.375"."""
    return f"{ratio:g}"


# --- the counters ------------------------------------------------------------


def live_links(build: Build, forwarding: tuple[str, ...], paired: bool) -> int:
    """Links a server can use. It is cabled to each switch the build has;
    without a pair, an LACP bond aggregates to one partner only."""
    cabled = SWITCHES if build.pair else (SWITCH_A,)
    links = len(set(forwarding) & set(cabled))
    return links if paired else min(links, 1)


def uplink_roles(
    build: Build, switch: str, up: tuple[str, ...], forwarding: tuple[str, ...], paired: bool,
) -> list[str]:
    """What each of one switch's four QSFP28 ports is doing, left to right.
    The pair-link ports are the last ``vlti_ports`` of the four. A pair-link
    port is live when both switches are up, which is before a rejoining
    switch forwards for servers."""
    k = build.vlti_ports if (paired and build.vlti_on == "100g") else 0
    spine = "spine" if switch in forwarding else "off"
    if switch in up and len(up) == 2:
        link = "vlti"
    else:
        link = "idle" if switch in forwarding else "off"
    return [spine] * (QSFP28_PORTS - k) + [link] * k


def _counters(
    build: Build,
    *,
    up: tuple[str, ...],
    forwarding: tuple[str, ...],
    paired: bool,
    served: bool,
) -> dict:
    """Every counter of one step, from the build, which switches are up and
    forwarding, whether they are a pair, and whether the rack has gone into
    service yet (a rack that never served is not 'down')."""
    bud = build_budget(build) if paired else oversub(servers=build_budget(build).servers)
    n = bud.servers
    connected = bool(forwarding)
    usable = live_links(build, forwarding, paired)
    roles_a = uplink_roles(build, SWITCH_A, up, forwarding, paired)
    roles_b = uplink_roles(build, SWITCH_B, up, forwarding, paired)
    lit_100 = sum(r in ("spine", "vlti") for r in roles_a + roles_b)
    link_live = paired and len(up) == 2
    sfp_link = 2 * build.vlti_ports if (link_live and build.vlti_on == "25g") else 0
    single = SWITCH_B if build.pair else SWITCH_A
    return dict(
        switches_up=list(up),
        switches_forwarding=list(forwarding),
        pair_formed=paired,
        ports_up_25=n * len(forwarding) + sfp_link,
        ports_up_100=lit_100,
        servers=n,
        down_gbps=bud.down_gbps if connected else 0,
        uplink_gbps=bud.up_gbps if connected else 0,
        oversub=bud.ratio if connected else 0.0,
        rack_uplink_gbps=bud.up_gbps * len(forwarding),
        vlti_on=build.vlti_on,
        vlti_ports=build.vlti_ports if paired else 0,
        vlti_live=link_live,
        uplink_roles_a=roles_a,
        uplink_roles_b=roles_b,
        servers_dual_homed=n if usable == 2 else 0,
        servers_single_homed=n if usable == 1 else 0,
        server_gbps_available=usable * SFP28_GBPS,
        servers_down=n if served and usable == 0 else 0,
        single_switch_servers_down=n if served and single not in forwarding else 0,
    )


# --- the arithmetic block ----------------------------------------------------


def build_rows() -> list[BuildRow]:
    """The builds table: each build's budget, and the default pair with one
    switch reloading."""
    rows = []
    for b in BUILDS:
        bud = build_budget(b)
        live = 2 if b.pair else 1
        rows.append(BuildRow(
            id=b.id, name=b.name, servers=bud.servers, down_gbps=bud.down_gbps,
            uplink_gbps=bud.up_gbps, oversub=bud.ratio,
            rack_uplink_gbps=bud.up_gbps * live,
            server_gbps_available=live * SFP28_GBPS,
            note=b.note, confirmed=b.vlti_on != "25g",
        ))
    bud = reload_budget(DEFAULT_BUILD)
    rows.append(BuildRow(
        id="reload", name="VLT pair (2 x 100 GbE pair link), one switch reloading",
        servers=bud.servers, down_gbps=bud.down_gbps, uplink_gbps=bud.up_gbps,
        oversub=bud.ratio, rack_uplink_gbps=bud.up_gbps,
        server_gbps_available=SFP28_GBPS,
        note=(
            "The pair-link ports on the switch still running carry nothing, so the "
            "whole rack leaves through its two spine ports. No server loses its link."
        ),
    ))
    return rows


def arithmetic(build_id: str = DEFAULT_BUILD.id) -> Arithmetic:
    build = BUILD_BY_ID[build_id]
    bud = build_budget(build)
    alone = oversub(servers=bud.servers)
    band = power_band()
    return Arithmetic(
        build_id=build.id,
        sfp28_ports=SFP28_PORTS,
        sfp28_gbps=SFP28_GBPS,
        qsfp28_ports=QSFP28_PORTS,
        qsfp28_gbps=QSFP28_GBPS,
        servers=bud.servers,
        vlti_on=build.vlti_on,
        vlti_ports=build.vlti_ports,
        down_gbps=bud.down_gbps,
        uplink_gbps_alone=alone.up_gbps,
        uplink_gbps_paired=bud.up_gbps,
        oversub_alone=alone.ratio,
        oversub_paired=bud.ratio,
        port_sum_gbps=port_sum_gbps(),
        published_capacity_gbps=PUBLISHED_CAPACITY_GBPS,
        line_rate_mpps=round(line_rate_mpps(port_sum_gbps()), 1),
        forwarding_figures=[
            ForwardingFigure(mpps=f.mpps, printed=f.printed, source=f.source)
            for f in FORWARDING_FIGURES
        ],
        buffer_mb=BUFFER_MB,
        buffer_per_port_mb=round(buffer_per_port_mb(), 3),
        buffer_per_port_ms=round(buffer_per_port_ms(), 3),
        uplink_burst_fill_us=round(burst_fill_us(QSFP28_PORTS * QSFP28_GBPS), 1),
        latency_ns=LATENCY_NS,
        power=PowerBand(
            typical_watts=band.typical_watts,
            max_watts=band.max_watts,
            headroom_watts=band.headroom_watts,
            amps_at_110=band.amps_110v,
            amps_at_220=band.amps_220v,
            btu_per_hour=band.btu_per_hour,
            computed_amps_at_110=round(band.computed_amps_110v, 2),
            computed_amps_at_220=round(band.computed_amps_220v, 2),
            computed_btu_per_hour=round(band.computed_btu_per_hour, 1),
            provenance=POWER_PROVENANCE,
        ),
        builds=build_rows(),
    )


ARITHMETIC = arithmetic()

_UP = ["spine-1", "spine-2", "uplinks"]
_PAIR = [SWITCH_A, "vlt-link", "heartbeat", SWITCH_B]


# --- the pair-forming step, one text per kind of pair link -------------------


def _vlt_step(build: Build) -> tuple[str, str]:
    """Label and description of the step where the pair forms."""
    bud = build_budget(build)
    alone = oversub(servers=bud.servers)
    r, r0 = ratio_text(bud.ratio), ratio_text(alone.ratio)
    k = build.vlti_ports
    if build.vlti_on == "25g":
        label = f"The pair link takes {k} server ports per switch: {bud.servers} servers, {r}:1"
        text = L(
            novice=(
                f"The two switches now join into a pair, so every server can "
                f"use both of its cables as one connection. They need cables "
                f"between them to stay in step. In this build those cables "
                f"use {k} of the 24 small server ports on each switch, and "
                f"all four big upward ports keep leading out of the rack. "
                f"That is why this rack holds {bud.servers} servers and not "
                f"24. The way out stays at {bud.up_gbps} gigabits per second "
                f"per switch against {bud.down_gbps} coming in, {r} to 1. "
                f"One warning: this project has not read Dell's rules on "
                f"which ports the pair link may use, so treat this build as "
                f"a question to check, not a recommendation."
            ),
            plain=(
                f"The switches form a pair. The link between them uses {k} "
                f"of each switch's 25-gigabit server ports, so the four "
                f"100-gigabit ports all stay as uplinks and the rack has "
                f"room for {bud.servers} servers. Per switch that is "
                f"{bud.down_gbps} Gb/s in and {bud.up_gbps} Gb/s out, {r}:1. "
                f"Whether Dell's software allows a pair link on these ports "
                f"was not checked for this twin."
            ),
            standard=(
                f"The switches form a VLT domain with the pair link (VLTi) "
                f"on {k} SFP28 ports per switch, {k * SFP28_GBPS} Gb/s. All "
                f"four QSFP28 ports stay on the spines: {bud.servers} x 25 = "
                f"{bud.down_gbps} Gb/s down against 4 x 100 = {bud.up_gbps} "
                f"Gb/s up, {r}:1, and {SFP28_PORTS - bud.servers} fewer servers "
                f"per switch. To confirm: the OS10 VLT guide's port rules "
                f"were not read for this twin, and a {k * SFP28_GBPS} Gb/s "
                f"pair link is narrow for a rack whose servers send "
                f"{bud.down_gbps}."
            ),
            technical=(
                f"VLT up with the VLTi on {k} x 25G SFP28 per peer; backup "
                f"link over OOB. Uplinks untouched: {bud.down_gbps}G down / "
                f"{bud.up_gbps}G up = {r}, {bud.servers} hosts per switch. "
                f"Unconfirmed against the OS10 guide; a {k * SFP28_GBPS}G "
                f"VLTi limits what can cross between peers when a host "
                f"loses one member."
            ),
            expert=(
                f"VLTi {k} x 25G (unconfirmed vs OS10 guide): {bud.down_gbps}/"
                f"{bud.up_gbps} = {r}, {bud.servers} hosts."
            ),
        )
        return label, text
    spent = {1: "a quarter", 2: "half"}[k]
    ports_word = "port" if k == 1 else "ports"
    label = f"The pair link takes {k} of the 4 uplink ports per switch: {r}:1"
    one_link = (
        " The pair link is a single cable here: if it fails, the two "
        "switches can no longer keep in step."
        if k == 1 else ""
    )
    text = L(
        novice=(
            f"The two switches now join into a pair, so every server can use "
            f"both of its cables as one connection. To stay in step they "
            f"need a fast cable between them, and the fast ports are the "
            f"four upward ones. In this build {k} of the four on each switch "
            f"{'becomes' if k == 1 else 'become'} the pair link. That leaves "
            f"{bud.up_gbps} gigabits per second going up against "
            f"{bud.down_gbps} coming in from the servers. The switch was "
            f"{r0} to 1; it is now {r} to 1. Nothing got slower. There are "
            f"just fewer ports left for the way out, because {spent} of them "
            f"now tie the pair together.{one_link}"
        ),
        plain=(
            f"The switches form a pair. The link between them takes {k} of "
            f"each switch's four 100-gigabit ports, which leaves "
            f"{bud.spine_ports} for the way out: {bud.up_gbps} Gb/s up "
            f"against {bud.down_gbps} Gb/s from the servers, {r}:1 where one "
            f"switch alone was {r0}:1. Having a second switch cost {spent} "
            f"of the uplink ports.{one_link}"
        ),
        standard=(
            f"The switches form a VLT domain. The pair link (VLTi) comes up "
            f"on {k} QSFP28 {ports_word} per switch and a heartbeat runs over "
            f"out-of-band management. That leaves ({QSFP28_PORTS} - {k}) x "
            f"100 = {bud.up_gbps} Gb/s up per switch against {bud.down_gbps} "
            f"down: {r}:1, from {r0}:1. The ports are as fast as they were; "
            f"there are fewer of them facing the spines. The pair answers "
            f"LACP with one identity, so every server's two cables form one "
            f"50 Gb/s bond. Redundancy spent {spent} of each switch's uplink "
            f"ports. The width of the pair link is a design choice, not a "
            f"Dell figure.{one_link}"
        ),
        technical=(
            f"VLT domain up: VLTi on {k} x 100G QSFP28 per peer, backup "
            f"destination over OOB management. Spine-facing capacity is "
            f"({QSFP28_PORTS} - {k}) x 100 = {bud.up_gbps}G against "
            f"{bud.down_gbps}G of host ports, {r} from {r0}. Hosts see one "
            f"LACP system ID and bond 2 x 25G. VLTi width is a design choice "
            f"here, not vendor guidance.{one_link}"
        ),
        expert=(
            f"VLTi {k} x 100G per peer: {bud.down_gbps}/{bud.up_gbps} = {r} "
            f"(was {r0}). Hosts LAG 2 x 25G."
        ),
    )
    return label, text


# --- the trace ---------------------------------------------------------------


def simulate(build_id: str = DEFAULT_BUILD.id) -> list[FabricState]:
    """The rack from dark to service, and one switch reloaded for an upgrade.
    ``build_id`` picks the build (``app.budget.BUILDS``); the default is the
    VLT pair with the pair link on two 100 GbE ports per switch."""
    build = BUILD_BY_ID[build_id]
    if not build.pair:
        return _simulate_single(build)
    bud = build_budget(build)
    alone = oversub(servers=bud.servers)
    n = bud.servers
    r, r0 = ratio_text(bud.ratio), ratio_text(alone.ratio)
    rack_up, rack_reload = 2 * bud.up_gbps, bud.up_gbps
    servers = list(SERVER_IDS[:n])
    idle = build.vlti_on == "100g"
    k = build.vlti_ports
    idle_note = (
        f" Switch A's {k} pair-link port{'s' if k > 1 else ''} "
        f"{'are' if k > 1 else 'is'} still set aside for a partner that is "
        f"not answering, so {'they carry' if k > 1 else 'it carries'} nothing."
        if idle else ""
    )
    vlt_label, vlt_text = _vlt_step(build)
    share_mb, share_ms = buffer_per_port_mb(), buffer_per_port_ms()
    c = lambda up, fwd, paired, served=True: _counters(  # noqa: E731
        build, up=up, forwarding=fwd, paired=paired, served=served)
    t_stage = 86_400
    t_reload = t_stage + 900
    t_rejoin = t_reload + 480
    t_steady = t_rejoin + 120
    states = [
        FabricState(
            step=0,
            phase="off",
            label="Two 1U switches at the top of a rack, dark",
            description=L(
                novice=(
                    f"Two network switches sit at the top of a rack of "
                    f"servers. A switch is the box that passes data between "
                    f"computers. Each of these has 24 small ports on its "
                    f"front for servers and four larger ports that lead up "
                    f"and out of the rack. Below are {n} servers, and each "
                    f"has two network cables: one to each switch. Nothing is "
                    f"powered yet. This twin is about one sum you can do "
                    f"from the front of the box: how much the servers can "
                    f"send, against how much can leave. There are only four "
                    f"ports for leaving, so it matters what each one is used "
                    f"for."
                ),
                plain=(
                    f"Two Dell top-of-rack switches, dark. Each has 24 ports "
                    f"for servers at 25 gigabits per second and four ports "
                    f"at 100 gigabits per second that lead out of the rack. "
                    f"{n} servers below each run one cable to each switch. "
                    f"The story is about those four ports and what they get "
                    f"used for."
                ),
                standard=(
                    f"Two PowerSwitch S5224F-ON switches sit in the top two "
                    f"rack units, dark. Each is 1RU with 24 SFP28 ports at "
                    f"25 GbE and 4 QSFP28 ports at 100 GbE (Dell). {n} "
                    f"servers below each run one 25 GbE cable to each "
                    f"switch. Four QSFP28 ports are all the uplink a switch "
                    f"has; how many of them end up tying the pair together "
                    f"is the design choice this twin is about."
                ),
                technical=(
                    f"Two S5224F-ON (24 x 25G SFP28, 4 x 100G QSFP28, "
                    f"Trident3-X5 per Dell's comparison page) racked and "
                    f"cabled, dark. {n} hosts, one 25G member to each "
                    f"switch. The four QSFP28 ports are the whole uplink "
                    f"budget."
                ),
                expert=(
                    f"2 x S5224F-ON (24 x 25G + 4 x 100G), dark. {n} hosts, "
                    f"one 25G link to each."
                ),
            ),
            active_regions=[],
            elapsed_seconds=0,
            cycle_cost=1,
            **c((), (), False, False),
        ),
        FabricState(
            step=1,
            phase="power",
            label="Supplies and fans come up",
            description=L(
                novice=(
                    "Both switches are switched on. Each has two power "
                    "supplies and four fan units at its back. Dell's sheet "
                    "gives two power figures for this switch: about 200 "
                    "watts in typical use and 455 watts at most. This twin "
                    "shows both and does not pretend to know what any one "
                    "moment draws in between. Those figures were copied "
                    "from the project's notes on Dell's sheet; the sheet "
                    "itself could not be opened today."
                ),
                plain=(
                    "Both switches power on. Each has two power supplies and "
                    "four fan modules. Dell's sheet lists 200 watts typical "
                    "and 455 watts maximum; the twin shows them as a range "
                    "and does not guess a number for each step. The figures "
                    "are quoted from notes on the sheet, which could not be "
                    "re-read today."
                ),
                standard=(
                    "Both switches power on, each from two AC supplies with "
                    "four fan modules. Dell's S5200-ON sheet gives 200 W "
                    "typical and 455 W maximum for the S5224F-ON (quoted in "
                    "the DCI-392 spec; the sheet refused this project's "
                    "request, so not re-read). The sheet does not split the "
                    "255 W between optics, fans and traffic, so the twin "
                    "draws the two figures as a band and puts no watts on a "
                    "step."
                ),
                technical=(
                    "Power on: 2 AC PSUs and 4 fan modules per switch, "
                    "200 W typical / 455 W max per the S5200-ON sheet as "
                    "quoted (not re-read; 403). No per-optic or per-load "
                    "split is published, so none is modelled."
                ),
                expert="Power on. 200 W typ / 455 W max (sheet, quoted, not re-read).",
            ),
            active_regions=["power-a", "power-b"],
            elapsed_seconds=5,
            cycle_cost=1,
            **c((), (), False, False),
        ),
        FabricState(
            step=2,
            phase="nos",
            label="Each switch boots its network OS",
            description=L(
                novice=(
                    "Each switch starts its operating system, the software "
                    "that decides where data goes. Dell sells this model as "
                    "an open networking switch, which means the owner can "
                    "choose which operating system runs on it. This twin "
                    "uses Dell's own, SmartFabric OS10. The two switches "
                    "start separately. They do not know about each other "
                    "yet, and no server can use them."
                ),
                plain=(
                    "Each switch boots its network operating system. Dell "
                    "lists this model under Open Networking, so the owner "
                    "picks the system; this twin runs Dell's SmartFabric "
                    "OS10. The two are still separate switches and no port "
                    "is passing data."
                ),
                standard=(
                    "Each switch boots its network OS; Dell lists the "
                    "S5224F-ON under Open Networking, and this twin runs "
                    "SmartFabric OS10. Two independent switches, ports not "
                    "yet forwarding. The E3200 twin follows a switch's boot "
                    "in detail."
                ),
                technical=(
                    "OS10 boots on both (ONIE-installed; the E3200 twin "
                    "walks that path). Standalone, no VLT domain, "
                    "front-panel ports down."
                ),
                expert="OS10 boots on both; standalone, ports down.",
            ),
            active_regions=[SWITCH_A, SWITCH_B],
            elapsed_seconds=180,
            cycle_cost=2,
            **c(SWITCHES, (), False, False),
        ),
        FabricState(
            step=3,
            phase="ports",
            label=f"One switch alone: {alone.down_gbps} Gb/s down, {alone.up_gbps} Gb/s up, {r0}:1",
            description=L(
                novice=(
                    f"Every port comes up, and here is the sum. {n} server "
                    f"ports at 25 gigabits per second each is "
                    f"{alone.down_gbps}. Four upward ports at 100 each is "
                    f"{alone.up_gbps}. If every server sent out of the rack "
                    f"as fast as it could at the same moment, the switch "
                    f"could pass {alone.up_gbps} of the {alone.down_gbps} "
                    f"and the rest would have to wait. Engineers write that "
                    f"as {r0} to 1 and call it oversubscription. It is "
                    f"normal: servers rarely all send at once. Notice what "
                    f"sets the number. The upward ports are four times "
                    f"faster than the server ports, but there are only four "
                    f"of them. The two switches are not a pair yet, so each "
                    f"server can use only one of its two cables."
                ),
                plain=(
                    f"All ports come up, each switch still on its own. "
                    f"{n} server ports at 25 is {alone.down_gbps} Gb/s in; "
                    f"four uplinks at 100 is {alone.up_gbps} Gb/s out. That "
                    f"is {r0}:1: with every server sending at full speed, "
                    f"some traffic waits. The count of uplink ports sets "
                    f"that figure. With no pair yet, a server uses one of "
                    f"its two cables."
                ),
                standard=(
                    f"All ports come up on both switches, each standalone "
                    f"with all four QSFP28 ports as uplinks. Per switch: "
                    f"{n} x 25 = {alone.down_gbps} Gb/s down, 4 x 100 = "
                    f"{alone.up_gbps} Gb/s up, so oversubscription is "
                    f"{alone.down_gbps} / {alone.up_gbps} = {r0}:1, computed "
                    f"from the port counts. Each uplink is four times a "
                    f"server port; the ratio comes from there being only "
                    f"four. Without a pair, a server's LACP bond aggregates "
                    f"links to one partner only, so every server runs on "
                    f"one 25 GbE link: two cables, not yet redundancy."
                ),
                technical=(
                    f"Standalone, 4 x 100G routed to the spines per switch: "
                    f"{alone.down_gbps}G of host ports over {alone.up_gbps}G "
                    f"of uplink = {r0}. No VLT, so each host LAG negotiates "
                    f"with one system ID and carries 1 x 25G. The ratio is "
                    f"set by the uplink port count, not the port speed."
                ),
                expert=(
                    f"Standalone: {alone.down_gbps}/{alone.up_gbps} = {r0}. "
                    f"No VLT: 1 x 25G live per host."
                ),
            ),
            active_regions=[*_UP, SWITCH_A, SWITCH_B, *servers],
            elapsed_seconds=240,
            cycle_cost=2,
            **c(SWITCHES, SWITCHES, False),
        ),
        FabricState(
            step=4,
            phase="vlt",
            label=vlt_label,
            description=vlt_text,
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=300,
            cycle_cost=2,
            **c(SWITCHES, SWITCHES, True),
        ),
        FabricState(
            step=5,
            phase="serve",
            label=f"{n} servers, two links each, {rack_up} Gb/s out of the rack",
            description=L(
                novice=(
                    f"The rack is at work. Each server's two cables act as "
                    f"one 50-gigabit connection, half through each switch. "
                    f"Add up the way out: {bud.up_gbps} from each switch is "
                    f"{rack_up} gigabits per second for the whole rack. The "
                    f"switch also has a memory, a 32-megabyte packet buffer, "
                    f"that holds data for a moment when a port is busy. "
                    f"Split evenly over 24 server ports it would be about "
                    f"{share_mb:.2f} megabytes a port, which a port empties in under "
                    f"half a thousandth of a second. In the real switch the "
                    f"memory is shared, so a busy port can borrow more."
                ),
                plain=(
                    f"Steady service. Every server has 50 Gb/s through the "
                    f"two switches, and the rack has {rack_up} Gb/s of "
                    f"uplink in total ({bud.up_gbps} per switch). The "
                    f"switch's 32 MB buffer, shared out evenly, would be "
                    f"{share_mb:.2f} MB per server port, about {share_ms:.2f} ms of sending. It "
                    f"is shared in practice, so one busy port can take more."
                ),
                standard=(
                    f"Steady service: {n} servers dual-homed, 50 Gb/s each, "
                    f"{bud.up_gbps} Gb/s up per switch and {rack_up} Gb/s "
                    f"for the rack, every counter computed from which "
                    f"switches forward. Dell lists a 32 MB packet buffer; "
                    f"an even share over 24 server ports is {share_mb:.2f} MB, which "
                    f"a 25 GbE port drains in {share_ms:.2f} ms. The buffer is shared, "
                    f"so a hot port can take more than its share: "
                    f"PhysicsFabric's buffer-sharing mode works that "
                    f"through."
                ),
                technical=(
                    f"{n} hosts x 2 x 25G LACP across the VLT peers; "
                    f"{bud.up_gbps}G spine-facing per peer, {rack_up}G for "
                    f"the rack. 32 MB shared buffer (Dell): a static 1/24 "
                    f"share is {share_mb:.2f} MB = {share_ms:.2f} ms at 25G; dynamic thresholds "
                    f"let a hot queue exceed it (see PhysicsFabric, buffer "
                    f"sharing)."
                ),
                expert=(
                    f"{n} hosts x 2 x 25G. {rack_up}G rack uplink. 32 MB / "
                    f"24 = {share_mb:.2f} MB = {share_ms:.2f} ms at 25G (static share)."
                ),
            ),
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=600,
            cycle_cost=2,
            **c(SWITCHES, SWITCHES, True),
        ),
        FabricState(
            step=6,
            phase="stage",
            label="A new OS image is staged on switch B",
            description=L(
                novice=(
                    "A day later the switches need a software update. An "
                    "update only takes effect when a switch restarts, and a "
                    "restarting switch passes no data. So the new software "
                    "is first copied onto switch B while it keeps working. "
                    "Nothing changes for any server at this step. The plan "
                    "is to restart one switch at a time, so the other can "
                    "carry the rack."
                ),
                plain=(
                    "A day in, an OS upgrade. The new image is copied to "
                    "switch B while it keeps forwarding, so nothing changes "
                    "yet. The switches will be reloaded one at a time, B "
                    "first, with the other carrying the rack."
                ),
                standard=(
                    "A day in, an OS upgrade begins. The new image is "
                    "staged on switch B while it keeps forwarding; every "
                    "counter is unchanged. The pair is upgraded one switch "
                    "at a time, which is the reason to have a pair. The "
                    "S5448F twin follows the same procedure on a larger "
                    "leaf."
                ),
                technical=(
                    "Image staged on B (the secondary in this trace); no "
                    "forwarding change. Rolling upgrade: reload B, let it "
                    "rejoin, then A. Only B's reload is traced."
                ),
                expert="Image staged on B; forwarding unchanged.",
            ),
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=t_stage,
            cycle_cost=1,
            **c(SWITCHES, SWITCHES, True),
        ),
        FabricState(
            step=7,
            phase="reload",
            label=f"Switch B reloads; the whole rack leaves through {rack_reload} Gb/s",
            description=L(
                novice=(
                    f"Switch B restarts to load the new software. Every "
                    f"server loses one of its two cables at that moment and "
                    f"carries on through switch A. The count of servers "
                    f"with no connection stays at zero. But look at what is "
                    f"left. Each server has 25 gigabits instead of 50. And "
                    f"the way out of the rack has dropped from {rack_up} "
                    f"gigabits per second to {rack_reload}, because only "
                    f"switch A's upward ports are working.{idle_note} If "
                    f"this rack had only one switch and it restarted, all "
                    f"{n} servers would be offline until it came back."
                ),
                plain=(
                    f"Switch B reloads. Every server drops to its one link "
                    f"on switch A: 25 Gb/s each, nobody disconnected. The "
                    f"rack's uplink falls from {rack_up} to {rack_reload} "
                    f"Gb/s, so switch A runs {bud.down_gbps} Gb/s of servers "
                    f"against {bud.up_gbps} up, {r}:1.{idle_note} A rack on "
                    f"one switch would have all {n} servers down for the "
                    f"reload."
                ),
                standard=(
                    f"Switch B reloads onto the new image. Every bond loses "
                    f"its member on B and carries on through switch A: "
                    f"servers down 0, each server at 25 Gb/s, half its "
                    f"bandwidth. The rack's uplink halves from {rack_up} to "
                    f"{rack_reload} Gb/s, and switch A alone runs "
                    f"{bud.down_gbps} down against {bud.up_gbps} up, "
                    f"{r}:1.{idle_note} The same reload on a single "
                    f"S5224F-ON would take all {n} servers offline. The "
                    f"reload takes eight minutes here (illustrative)."
                ),
                technical=(
                    f"B reloads. All LAGs run on their A member: 0 hosts "
                    f"down, 25G each. Rack uplink {rack_up}G -> "
                    f"{rack_reload}G; A carries {bud.down_gbps}G of host "
                    f"ports over {bud.up_gbps}G, {r}.{idle_note} No "
                    f"redundancy until B is back. Single-switch "
                    f"counterfactual: {n} hosts down."
                ),
                expert=(
                    f"B reload: LAGs to 1 member, 25G/host, rack uplink "
                    f"{rack_up}G -> {rack_reload}G ({r} on A). 0 down vs {n} "
                    f"single-switch."
                ),
            ),
            active_regions=[*_UP, SWITCH_A, *servers],
            elapsed_seconds=t_reload,
            cycle_cost=6,
            **c((SWITCH_A,), (SWITCH_A,), True),
        ),
        FabricState(
            step=8,
            phase="rejoin",
            label="Switch B rejoins the pair; its server ports stay down while it catches up",
            description=L(
                novice=(
                    "Switch B is running again on the new software. It "
                    "finds switch A and rejoins the pair. It does not start "
                    "passing data for servers straight away, though. First "
                    "it has to copy from switch A the list of which "
                    "computer is where. If it opened its server ports "
                    "before that list was complete, some data would be sent "
                    "to the wrong place and lost. So for a short while the "
                    "rack is still running on switch A alone, by design."
                ),
                plain=(
                    "Switch B is back on the new version and rejoins the "
                    "pair. Its server ports are held down while it copies "
                    "switch A's address tables, so that it does not forward "
                    "traffic it cannot yet place. Until they open, every "
                    "server is still on one link."
                ),
                standard=(
                    "Switch B boots the new version and rejoins the VLT "
                    "domain as secondary. Its server-facing ports are held "
                    "down while it syncs MAC and ARP state from switch A "
                    "(the delay-restore timer; its default was not read for "
                    "this twin, and the S5448F twin follows it). Every bond "
                    "is still on one member and the rack's uplink is still "
                    f"{rack_reload} Gb/s."
                ),
                technical=(
                    "B up on the new image, VLT peer session re-established, "
                    "B secondary. VLT ports held by delay-restore pending "
                    "table sync (default not read here). Hosts still on the "
                    f"A member; rack uplink {rack_reload}G."
                ),
                expert="B rejoins as secondary; VLT ports held (delay-restore). Still 1 member/host.",
            ),
            active_regions=[SWITCH_A, "vlt-link", "heartbeat", SWITCH_B, *servers],
            elapsed_seconds=t_rejoin,
            cycle_cost=2,
            **c(SWITCHES, (SWITCH_A,), True),
        ),
        FabricState(
            step=9,
            phase="steady",
            label="Whole again, and no server lost its link",
            description=L(
                novice=(
                    f"Switch B's server ports open and the rack is back to "
                    f"normal: every server on two cables, 50 gigabits each, "
                    f"{rack_up} gigabits per second out of the rack. Over "
                    f"the whole story no server was ever without a "
                    f"connection. That is what the second switch bought. "
                    f"What it cost is on the front of the box: each switch "
                    f"now runs at {r} to 1 where one switch alone would be "
                    f"{r0} to 1, and for the minutes switch B was away "
                    f"every server had half its speed."
                ),
                plain=(
                    f"Switch B's ports come back and every server has two "
                    f"links again. No server lost its connection at any "
                    f"step. The cost of the pair: {r}:1 per switch against "
                    f"{r0}:1 for one switch alone, all the time, and half "
                    f"of every server's bandwidth during the reload."
                ),
                standard=(
                    f"Steady: {n} servers dual-homed, {r}:1 per switch, "
                    f"{rack_up} Gb/s out of the rack, servers down 0 on "
                    f"every step including the reload. The ledger of "
                    f"redundancy: {r}:1 against {r0}:1 for one switch "
                    f"alone, always; half of every server's bandwidth and "
                    f"half the rack's uplink while switch B was away. One "
                    f"switch would have been {r0}:1 and would have taken "
                    f"the rack down for the reload. Switch A's own upgrade "
                    f"is the same story mirrored and is not traced."
                ),
                technical=(
                    f"Delay-restore expires, B's VLT ports forward, LAGs "
                    f"back to 2 members. Steady at {r} per peer, "
                    f"{rack_up}G rack uplink, 0 hosts down throughout. Cost: "
                    f"{r} vs {r0} standalone, plus 50% host bandwidth and "
                    f"50% rack uplink during the reload window."
                ),
                expert=(
                    f"Whole. 0 down throughout; {r} vs {r0} standalone, 50% "
                    f"BW during reload."
                ),
            ),
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=t_steady,
            cycle_cost=1,
            **c(SWITCHES, SWITCHES, True),
        ),
    ]
    return states


def _simulate_single(build: Build) -> list[FabricState]:
    """The same rack on one switch: 1.5:1, and a reload takes it all down."""
    bud = build_budget(build)
    n = bud.servers
    r = ratio_text(bud.ratio)
    servers = list(SERVER_IDS[:n])
    one = (SWITCH_A,)
    c = lambda up, fwd, served=True: _counters(  # noqa: E731
        build, up=up, forwarding=fwd, paired=False, served=served)
    t_stage = 86_400
    t_reload = t_stage + 900
    t_steady = t_reload + 480
    return [
        FabricState(
            step=0,
            phase="off",
            label="One 1U switch at the top of a rack, dark",
            description=L(
                novice=(
                    f"This time the rack has one switch, not two. It has 24 "
                    f"small ports for servers and four larger ports leading "
                    f"up and out. {n} servers below each run one network "
                    f"cable to it. The second switch drawn beside it is not "
                    f"there in this build; it stays dark so you can compare. "
                    f"One switch is the cheaper rack, and it gets the best "
                    f"sum this box can give. Watch what happens when it has "
                    f"to restart."
                ),
                plain=(
                    f"One switch, no pair. {n} servers each run a single "
                    f"25-gigabit cable to it, and all four 100-gigabit "
                    f"ports lead out of the rack. The second switch on the "
                    f"map is absent in this build and stays dark."
                ),
                standard=(
                    f"One PowerSwitch S5224F-ON, dark, and {n} servers with "
                    f"one 25 GbE cable each. All four QSFP28 ports go to the "
                    f"spines; there is no peer, no pair link, and switch B "
                    f"on the map is not in this build."
                ),
                technical=(
                    f"Single S5224F-ON ToR, {n} single-homed hosts at 25G, "
                    f"4 x 100G routed uplinks. No VLT peer; switch B is "
                    f"drawn but absent."
                ),
                expert=f"1 x S5224F-ON, {n} single-homed hosts, 4 x 100G up. Dark.",
            ),
            active_regions=[],
            elapsed_seconds=0,
            cycle_cost=1,
            **c((), (), False),
        ),
        FabricState(
            step=1,
            phase="power",
            label="Supplies and fans come up on the one switch",
            description=L(
                novice=(
                    "The switch is switched on. It has two power supplies, "
                    "so losing one supply does not stop it. That protects "
                    "against a failed supply or a pulled power cord. It "
                    "does not protect against the switch itself having to "
                    "restart, which is what this build is here to show."
                ),
                plain=(
                    "The switch powers on from its two supplies. Two "
                    "supplies cover a failed supply or feed. They do "
                    "nothing for a restart of the switch itself."
                ),
                standard=(
                    "The switch powers on from two AC supplies with four "
                    "fan modules (Dell's S5200-ON sheet as quoted; not "
                    "re-read). Two supplies make the power redundant, not "
                    "the switch: a reload still stops every port."
                ),
                technical=(
                    "Power on, 2 PSUs / 4 fan modules (sheet, quoted). PSU "
                    "redundancy covers a feed or supply; the forwarding "
                    "plane is still a single point of failure."
                ),
                expert="Power on. PSU-redundant, switch is still the SPOF.",
            ),
            active_regions=["power-a"],
            elapsed_seconds=5,
            cycle_cost=1,
            **c((), (), False),
        ),
        FabricState(
            step=2,
            phase="nos",
            label="The switch boots its network OS",
            description=L(
                novice=(
                    "The switch starts its operating system, the software "
                    "that decides where data goes. This twin runs Dell's "
                    "SmartFabric OS10. No server can use the switch until "
                    "it has finished starting."
                ),
                plain=(
                    "The switch boots SmartFabric OS10. Its ports are down "
                    "until the boot is finished."
                ),
                standard=(
                    "The switch boots its network OS (SmartFabric OS10 in "
                    "this twin; Dell lists the model under Open "
                    "Networking). Ports are not yet forwarding."
                ),
                technical="OS10 boots; front-panel ports down until the control plane is up.",
                expert="OS10 boots; ports down.",
            ),
            active_regions=[SWITCH_A],
            elapsed_seconds=180,
            cycle_cost=2,
            **c(one, (), False),
        ),
        FabricState(
            step=3,
            phase="ports",
            label=f"One switch alone: {bud.down_gbps} Gb/s down, {bud.up_gbps} Gb/s up, {r}:1",
            description=L(
                novice=(
                    f"Every port comes up, and here is the sum. {n} server "
                    f"ports at 25 gigabits per second each is "
                    f"{bud.down_gbps}. Four upward ports at 100 each is "
                    f"{bud.up_gbps}. So if every server sent out of the "
                    f"rack at full speed at once, {bud.up_gbps} of the "
                    f"{bud.down_gbps} could leave and the rest would wait. "
                    f"That is {r} to 1, and it is the best this switch "
                    f"offers, because all four upward ports are used for "
                    f"the way out and none for a partner."
                ),
                plain=(
                    f"All ports up. {n} x 25 is {bud.down_gbps} Gb/s from "
                    f"the servers and 4 x 100 is {bud.up_gbps} Gb/s out: "
                    f"{r}:1, the lowest ratio a full rack gets on this "
                    f"switch, because no port is given to a pair link."
                ),
                standard=(
                    f"All ports up, all four QSFP28 ports on the spines: "
                    f"{n} x 25 = {bud.down_gbps} Gb/s down, 4 x 100 = "
                    f"{bud.up_gbps} Gb/s up, {r}:1, computed from the port "
                    f"counts. This is the lowest ratio a full rack reaches "
                    f"on an S5224F-ON, and it is reached by having no peer."
                ),
                technical=(
                    f"{bud.down_gbps}G of host ports over {bud.up_gbps}G of "
                    f"routed uplink = {r}. Best case for a fully populated "
                    f"switch: no QSFP28 spent on a VLTi."
                ),
                expert=f"{bud.down_gbps}/{bud.up_gbps} = {r}; no VLTi.",
            ),
            active_regions=[*_UP, SWITCH_A, *servers],
            elapsed_seconds=240,
            cycle_cost=2,
            **c(one, one),
        ),
        FabricState(
            step=4,
            phase="serve",
            label=f"{n} servers on one link each, {bud.up_gbps} Gb/s out of the rack",
            description=L(
                novice=(
                    f"The rack is at work. Each server has one 25-gigabit "
                    f"connection, and {bud.up_gbps} gigabits per second can "
                    f"leave the rack. That is the same way out a pair of "
                    f"these switches has when two ports on each tie the "
                    f"pair together. The difference is that each server "
                    f"here has one cable, not two, and one switch to depend "
                    f"on."
                ),
                plain=(
                    f"Steady service: {n} servers at 25 Gb/s each and "
                    f"{bud.up_gbps} Gb/s of uplink. A pair with a two-port "
                    f"100-gigabit pair link has the same {bud.up_gbps} Gb/s "
                    f"for the rack, with two links per server."
                ),
                standard=(
                    f"Steady service: {n} servers single-homed at 25 Gb/s, "
                    f"{bud.up_gbps} Gb/s up, {r}:1. The default pair, with "
                    f"two QSFP28 ports per switch on the pair link, also "
                    f"has {bud.up_gbps} Gb/s out of the rack (2 x 200); it "
                    f"spends a second switch to give every server a second "
                    f"link, not to add uplink."
                ),
                technical=(
                    f"{n} hosts x 1 x 25G, {bud.up_gbps}G up, {r}. Rack "
                    f"uplink equals the default VLT pair's (2 x 200G); the "
                    f"pair buys a second host link and a survivable reload."
                ),
                expert=f"{n} x 25G single-homed, {bud.up_gbps}G up ({r}).",
            ),
            active_regions=[*_UP, SWITCH_A, *servers],
            elapsed_seconds=600,
            cycle_cost=2,
            **c(one, one),
        ),
        FabricState(
            step=5,
            phase="stage",
            label="A new OS image is staged on the switch",
            description=L(
                novice=(
                    "A day later the switch needs a software update. The "
                    "new software is copied onto it while it keeps working, "
                    "so nothing changes yet. But the update only takes "
                    "effect when the switch restarts, and there is no other "
                    "switch to carry the rack while it does."
                ),
                plain=(
                    "The new image is copied to the switch while it "
                    "forwards. Nothing changes yet. It still has to reload "
                    "to run it, and nothing else can carry the rack."
                ),
                standard=(
                    "A day in, the new OS image is staged while the switch "
                    "keeps forwarding. Every counter is unchanged. The "
                    "reload that follows has no peer to hide behind, so it "
                    "needs a maintenance window."
                ),
                technical=(
                    "Image staged; forwarding unchanged. No peer, so the "
                    "activation reload is a full outage for the rack."
                ),
                expert="Image staged. Reload = rack outage.",
            ),
            active_regions=[*_UP, SWITCH_A, *servers],
            elapsed_seconds=t_stage,
            cycle_cost=1,
            **c(one, one),
        ),
        FabricState(
            step=6,
            phase="reload",
            label=f"The switch reloads, and all {n} servers lose their link",
            description=L(
                novice=(
                    f"The switch restarts to load the new software. While "
                    f"it does, no data passes through it, and it is the "
                    f"only switch. All {n} servers are cut off from the "
                    f"network until it comes back. Nothing is broken; this "
                    f"is an ordinary update. The servers themselves keep "
                    f"running, but nobody can reach them. That is the price "
                    f"of the cheaper rack."
                ),
                plain=(
                    f"The switch reloads. With no second switch, all {n} "
                    f"servers have no link and the rack has no uplink until "
                    f"the reload finishes. In a pair this step leaves "
                    f"servers down at 0."
                ),
                standard=(
                    f"The switch reloads onto the new image. Servers down "
                    f"is {n}, computed from no switch forwarding; uplink is "
                    f"0. In the default pair this same step shows servers "
                    f"down 0 at half bandwidth. The reload takes eight "
                    f"minutes here (illustrative)."
                ),
                technical=(
                    f"Reload: forwarding plane down, {n} hosts isolated, "
                    f"0G uplink. The VLT builds ride this step on the peer "
                    f"with 0 hosts down."
                ),
                expert=f"Reload: {n} hosts down, 0G up.",
            ),
            active_regions=["power-a"],
            elapsed_seconds=t_reload,
            cycle_cost=6,
            **c((), ()),
        ),
        FabricState(
            step=7,
            phase="steady",
            label=f"Back in service after an outage for all {n} servers",
            description=L(
                novice=(
                    f"The switch is back and every server is connected "
                    f"again. One switch gave this rack its best sum, {r} to "
                    f"1, and the lowest cost. It also meant that an "
                    f"ordinary software update took every server off the "
                    f"network for several minutes. A second switch fixes "
                    f"that, and on this model it is paid for out of the "
                    f"four upward ports."
                ),
                plain=(
                    f"The switch is forwarding again on the new version. "
                    f"One switch kept the rack at {r}:1 and cost an outage "
                    f"for all {n} servers. A pair avoids the outage and "
                    f"pays for it in uplink ports."
                ),
                standard=(
                    f"Steady again on the new version: {n} servers at 25 "
                    f"Gb/s, {r}:1. The ledger for one switch: the lowest "
                    f"ratio and the lowest cost, and every reload is an "
                    f"outage for the whole rack. The pair builds trade "
                    f"uplink ports for a reload nobody notices."
                ),
                technical=(
                    f"Back at {r}, {n} hosts single-homed. Trade-off versus "
                    f"VLT: best oversubscription, no host redundancy, every "
                    f"activation reload is rack downtime."
                ),
                expert=f"Back at {r}. Cost: every reload is a rack outage.",
            ),
            active_regions=[*_UP, SWITCH_A, *servers],
            elapsed_seconds=t_steady,
            cycle_cost=1,
            **c(one, one),
        ),
    ]
