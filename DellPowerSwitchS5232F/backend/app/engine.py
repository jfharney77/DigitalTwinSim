"""Pure engine for a row of leaf pairs under PowerSwitch S5232F-ON spines.

``simulate()`` returns the deterministic trace of a small leaf-spine fabric:
two spines, sixteen leaves in eight pairs, one spine reloaded for an
upgrade, then two more spines, sixteen more leaves, and a spine failure.
Same purity rule as every other twin in this repo: no FastAPI, no IO, no
timers.

The one idea: a spine's port count is the size of the fabric, and the
number of spines is how much of it survives one failure. Each leaf spreads
four 100 GbE uplinks evenly over the spines, so with two spines a spine
gives each leaf two of its 32 ports and holds 16 leaves; with four it gives
one and holds 32. A leaf is 3:1 either way. Losing a spine takes half a
leaf's uplink with two spines and a quarter with four. Every counter comes
from ``app.fabric`` and from which spines are forwarding; nothing is typed
in.

Sourced, quoted and illustrative figures are split in ``app/fabric.py`` and
the README. Illustrative here: the leaf (an S5248F-ON with all four QSFP28
ports as uplinks, in VLT pairs), the order of events, the upgrade, the
failure, and every elapsed time.
"""

from __future__ import annotations

from .fabric import (
    BUFFER_MB,
    BUFFER_SHARE_ESTIMATE,
    CAPACITY_GBPS,
    DESIGN_SPINES,
    FORWARDING_FIGURES,
    LATENCY_NS,
    LEAF_SERVER_GBPS,
    LEAF_SERVER_PORTS,
    LEAF_UPLINKS,
    MAX_WATTS,
    PORT_GBPS,
    QUOTED_NOTE,
    SFP_GBPS,
    SFP_PORTS,
    SPINE_PORTS,
    TYPICAL_WATTS,
    design,
    frame_bytes_at,
    incast_ms,
    leaf_down_gbps,
    leaf_up_gbps,
    line_rate_bpps,
    links_per_leaf_per_spine,
    max_leaves,
    paths_per_server,
    port_sum_gbps,
    ratio,
    server_ports,
    spine_watts,
)
from .leveling import L
from .models import Arithmetic, DesignRow, ForwardingFigure, RowState

PHASES = (
    "off", "cable", "routes", "serve", "reload", "rejoin", "grow", "fill", "fail", "steady",
)

SPINE_IDS = ("spine-a", "spine-b", "spine-c", "spine-d")
PAIR_IDS = tuple(f"pair-{i:02d}" for i in range(1, 17))
SERVERS = "servers"

LEAF_DESIGN_NOTE = (
    "The leaf is this twin's illustration: a Dell PowerSwitch S5248F-ON with all "
    "four 100 GbE QSFP28 ports as uplinks and its two QSFP28-DD ports as the pair "
    "link, two leaves to a rack. Dell's product page calls the S5232F-ON a "
    "spine/leaf switch; this twin uses it only as a spine."
)


def ratio_text(r: float) -> str:
    """3.0 -> "3:1", 0 -> "none"."""
    return f"{r:g}:1" if r else "none"


def _counters(states: tuple[str, ...], *, leaves: int, in_service: bool) -> dict:
    """Every counter of one step, from the four spine positions, the number
    of leaves, and whether the fabric has gone into service."""
    installed = sum(s != "absent" for s in states)
    up = sum(s == "up" for s in states)
    powered = sum(s in ("up", "reloading", "failed") for s in states)
    links = links_per_leaf_per_spine(installed)
    used = leaves * links
    assert used <= SPINE_PORTS
    down = leaf_down_gbps() if leaves else 0
    upg = leaf_up_gbps(installed, up) if leaves else 0
    r = ratio(down, upg)
    ports = server_ports(leaves)
    paths = paths_per_server(up, links) if (in_service and leaves) else 0
    away = any(s in ("reloading", "failed") for s in states)
    return dict(
        spine_states=list(states),
        spines=installed,
        spines_up=up,
        links_per_leaf_per_spine=links,
        leaves=leaves,
        leaf_pairs=leaves // 2,
        server_ports=ports,
        spine_ports_used=used,
        spine_ports_free=SPINE_PORTS - used,
        links_up=leaves * links * up,
        leaf_down_gbps=down,
        leaf_uplink_gbps=upg,
        leaf_oversub=r,
        leaf_ratio=ratio_text(r),
        paths_per_server=paths,
        server_ports_cut_off=ports if (in_service and paths == 0) else 0,
        one_spine_server_ports_cut_off=ports if (in_service and away) else 0,
        spine_watts=spine_watts(powered),
    )


# --- the arithmetic block ----------------------------------------------------


def design_rows() -> list[DesignRow]:
    rows = []
    for n in DESIGN_SPINES:
        d = design(n)
        rows.append(DesignRow(
            spines=d.spines, links_per_leaf_per_spine=d.links, leaves=d.leaves,
            leaf_pairs=d.pairs, server_ports=d.server_ports, oversub=d.ratio,
            uplink_gbps_one_down=d.up_gbps_one_down, oversub_one_down=d.ratio_one_down,
            share_lost_pct=d.share_lost_pct, typical_watts=d.typical_watts,
        ))
    return rows


def arithmetic() -> Arithmetic:
    return Arithmetic(
        spine_ports=SPINE_PORTS,
        port_gbps=PORT_GBPS,
        fibre_ports=SFP_PORTS,
        fibre_gbps=SFP_GBPS,
        capacity_gbps=CAPACITY_GBPS,
        port_sum_gbps=port_sum_gbps(),
        min_frame_bpps=round(line_rate_bpps(), 3),
        forwarding_figures=[
            ForwardingFigure(
                bpps=f.bpps, printed=f.printed, source=f.source,
                line_rate_frame_bytes=round(frame_bytes_at(f.bpps), 1),
            )
            for f in FORWARDING_FIGURES
        ],
        buffer_mb=BUFFER_MB,
        latency_ns=LATENCY_NS,
        buffer_share_estimate=BUFFER_SHARE_ESTIMATE,
        incast_senders=4,
        incast_share_ms=round(incast_ms(), 3),
        incast_whole_ms=round(incast_ms(share=1.0), 3),
        leaf_server_ports=LEAF_SERVER_PORTS,
        leaf_server_gbps=LEAF_SERVER_GBPS,
        leaf_uplinks=LEAF_UPLINKS,
        leaf_down_gbps=leaf_down_gbps(),
        typical_watts=TYPICAL_WATTS,
        max_watts=MAX_WATTS,
        power_provenance=QUOTED_NOTE,
        designs=design_rows(),
        leaf_design_note=LEAF_DESIGN_NOTE,
    )


ARITHMETIC = arithmetic()


# --- the trace ---------------------------------------------------------------


def simulate() -> list[RowState]:
    """The row from two dark spines to 32 leaves on four, with one spine
    reloaded on the way and one failed at the end."""
    two, four = design(2), design(4)
    down = leaf_down_gbps()
    up = LEAF_UPLINKS * PORT_GBPS
    r = ratio_text(two.ratio)
    r2, r4 = ratio_text(two.ratio_one_down), ratio_text(four.ratio_one_down)
    n2, n4 = two.leaves, four.leaves
    sp2, sp4 = two.server_ports, four.server_ports
    w2, w4 = two.typical_watts, four.typical_watts
    first, later = list(PAIR_IDS[: two.pairs]), list(PAIR_IDS[two.pairs: four.pairs])
    every = list(PAIR_IDS[: four.pairs])
    ab, abcd = list(SPINE_IDS[:2]), list(SPINE_IDS)
    c = lambda states, leaves, served=True: _counters(  # noqa: E731
        states, leaves=leaves, in_service=served)
    t_reload = 86_400
    t_grow = 30 * 86_400
    t_fail = 90 * 86_400
    states = [
        RowState(
            step=0,
            phase="off",
            label="Two spines, 32 ports each, dark",
            description=L(
                novice=(
                    "A row of racks needs its switches joined together, so "
                    "a server in one rack can talk to a server in another. "
                    "The usual way is two layers. Each rack has a pair of "
                    "switches of its own, called leaves. Above the racks "
                    "sit a few switches called spines, and every leaf has "
                    "a cable to every spine. This twin is about the spine: "
                    "a Dell PowerSwitch S5232F-ON. It is one flat box with "
                    f"{SPINE_PORTS} fast ports, each 100 gigabits per "
                    "second. Two of them are in the rack and switched off. "
                    "The question is how many racks they can join, and "
                    "what happens when one of them stops."
                ),
                plain=(
                    "Two Dell PowerSwitch S5232F-ON switches, dark. Each "
                    f"has {SPINE_PORTS} ports at 100 gigabits per second. "
                    "They will be the spines: the layer every rack's "
                    "switches connect up to. Each rack switch (a leaf) "
                    f"brings {LEAF_UPLINKS} uplinks and shares them evenly "
                    "between the spines. The leaf used here is this twin's "
                    "choice, not a Dell design."
                ),
                standard=(
                    "Two PowerSwitch S5232F-ON switches are racked as "
                    f"spines, dark. Each is 1RU with {SPINE_PORTS} QSFP28 "
                    "ports at 100 GbE and 2 SFP+ (Dell). The leaves below "
                    "will be S5248F-ON switches in VLT pairs, each with 48 "
                    f"x 25 GbE server ports and {LEAF_UPLINKS} x 100 GbE "
                    "uplinks spread evenly over the spines. That leaf "
                    "design is the twin's illustration. A spine's "
                    f"{SPINE_PORTS} ports, divided by the links each leaf "
                    "lands on it, is how many leaves the fabric can have."
                ),
                technical=(
                    f"2 x S5232F-ON as spines ({SPINE_PORTS} x 100G QSFP28, "
                    f"2 x SFP+), dark. Leaves: S5248F-ON VLT pairs, 48 x "
                    f"25G down, {LEAF_UPLINKS} x 100G up, uplinks spread "
                    "evenly (illustrative). Leaves = spine ports / links "
                    "per leaf per spine."
                ),
                expert=f"2 x S5232F-ON spines, {SPINE_PORTS} x 100G each. Dark.",
            ),
            active_regions=[],
            elapsed_seconds=0,
            **c(("dark", "dark", "absent", "absent"), 0, served=False),
        ),
        RowState(
            step=1,
            phase="cable",
            label=f"{n2} leaves cabled: all {SPINE_PORTS} ports on each spine are used",
            description=L(
                novice=(
                    f"The spines are on, and eight racks are cabled in. "
                    f"Each rack has two leaves, so that is {n2} leaves. "
                    f"Every leaf has {LEAF_UPLINKS} cables going up, and "
                    f"with two spines it sends {two.links} to each. So "
                    f"each spine receives {n2} times {two.links} cables: "
                    f"{SPINE_PORTS}. That is every port it has. The row "
                    f"is full at eight racks. Nothing is wrong and "
                    f"nothing is slow; there is simply no port left to "
                    f"plug a ninth rack into. On a spine, the number of "
                    f"ports is the size of the network."
                ),
                plain=(
                    f"Eight pairs of leaves are cabled: {n2} leaves. With "
                    f"two spines each leaf puts {two.links} of its "
                    f"{LEAF_UPLINKS} uplinks on each spine, so a spine "
                    f"needs {n2} x {two.links} = {SPINE_PORTS} ports, all "
                    f"it has. Two spines hold {n2} leaves and no more. "
                    f"That is {sp2} server ports."
                ),
                standard=(
                    f"Both spines boot and eight VLT pairs are cabled, "
                    f"{two.links} links per leaf per spine. Each spine "
                    f"terminates {n2} x {two.links} = {SPINE_PORTS} links: "
                    f"{SPINE_PORTS} of {SPINE_PORTS} ports used, 0 free. "
                    f"So two spines hold {SPINE_PORTS} / {two.links} = "
                    f"{n2} leaves, which is {n2} x 48 = {sp2} server "
                    f"ports at 25 GbE. The port count, not the speed, is "
                    f"what stops a seventeenth leaf. No routes yet."
                ),
                technical=(
                    f"8 VLT pairs cabled at {two.links} x 100G per leaf "
                    f"per spine: {n2} x {two.links} = {SPINE_PORTS}/"
                    f"{SPINE_PORTS} ports per spine. max_leaves(2) = {n2}, "
                    f"{sp2} x 25G host ports. Links up, no routing yet."
                ),
                expert=f"{n2} leaves x {two.links} links = {SPINE_PORTS}/{SPINE_PORTS} per spine. Full.",
            ),
            active_regions=[*ab, *first],
            elapsed_seconds=7_200,
            cycle_cost=4,
            **c(("up", "up", "absent", "absent"), n2, served=False),
        ),
        RowState(
            step=2,
            phase="routes",
            label="A routing session on every link; each server has eight uplinks to leave on",
            description=L(
                novice=(
                    "The cables are in, but a switch does not send traffic "
                    "down a cable until it has agreed with the switch at "
                    "the other end about what lies beyond it. Now every "
                    "leaf and every spine has done that, cable by cable: "
                    f"{n2 * LEAF_UPLINKS} agreements, one per cable. A "
                    "server is plugged into both leaves of its rack, and "
                    f"each leaf has {LEAF_UPLINKS} cables up. So its "
                    f"traffic has {paths_per_server(2, two.links)} cables to "
                    "choose from to leave the rack, and the leaves spread "
                    "the load across them."
                ),
                plain=(
                    "Routing comes up on every leaf-to-spine link: "
                    f"{n2 * LEAF_UPLINKS} links, each with its own "
                    "session. A server connects to both leaves of its "
                    f"pair, and each leaf has {two.links} links to each "
                    f"of 2 spines, so its traffic can leave on "
                    f"{paths_per_server(2, two.links)} links. The leaves "
                    "share traffic across the equal paths."
                ),
                standard=(
                    f"A BGP session comes up on each of the {n2} x "
                    f"{LEAF_UPLINKS} = {n2 * LEAF_UPLINKS} leaf-to-spine "
                    f"links, and each leaf learns every other rack "
                    f"through both spines. A dual-homed server's traffic "
                    f"can leave its rack on 2 leaves x {two.links} links "
                    f"x 2 spines = {paths_per_server(2, two.links)} "
                    f"links, used together by equal-cost multipath. The "
                    f"twin counts the links; it does not model the "
                    f"hashing. One session per link is the twin's "
                    f"illustration of a routed fabric."
                ),
                technical=(
                    f"eBGP on all {n2 * LEAF_UPLINKS} leaf-spine links; "
                    f"ECMP over {LEAF_UPLINKS} uplinks per leaf. "
                    f"Dual-homed host: 2 x {two.links} x 2 = "
                    f"{paths_per_server(2, two.links)} first-hop uplinks. "
                    f"Hashing not modelled."
                ),
                expert=(
                    f"{n2 * LEAF_UPLINKS} sessions up; "
                    f"{paths_per_server(2, two.links)} uplinks per dual-homed host."
                ),
            ),
            active_regions=[*ab, *first],
            elapsed_seconds=9_000,
            **c(("up", "up", "absent", "absent"), n2),
        ),
        RowState(
            step=3,
            phase="serve",
            label=f"In service: each leaf {down:,} Gb/s down, {up} Gb/s up, {r}",
            description=L(
                novice=(
                    f"The row is carrying traffic. Do the sum for one "
                    f"leaf. Its 48 server ports at 25 gigabits per second "
                    f"add to {down:,}. Its {LEAF_UPLINKS} uplinks at 100 "
                    f"add to {up}. If every server sent to another rack "
                    f"at full speed at once, three times more would "
                    f"arrive than could leave. Engineers write that as "
                    f"{r}. It is a normal figure for a rack, because "
                    f"servers are almost never all flat out, and never "
                    f"all sending the same way. The two spines together "
                    f"use about {w2} watts in typical running, by a Dell "
                    f"figure this project could not re-read today."
                ),
                plain=(
                    f"Traffic flows. One leaf has 48 x 25 = {down:,} Gb/s "
                    f"of server ports and {LEAF_UPLINKS} x 100 = {up} "
                    f"Gb/s of uplink: {r}. {sp2} server ports hang off "
                    f"the two spines. The spines draw about {w2} W "
                    f"together at Dell's typical figure (quoted, not "
                    f"re-read)."
                ),
                standard=(
                    f"The fabric serves. Per leaf: 48 x 25 = {down:,} "
                    f"Gb/s down against {LEAF_UPLINKS} x 100 = {up} Gb/s "
                    f"up, {r}, with half of the uplink on each spine. "
                    f"{sp2} server ports at 25 GbE, "
                    f"{paths_per_server(2, two.links)} uplinks per "
                    f"dual-homed server. Typical spine power is 2 x "
                    f"{TYPICAL_WATTS} = {w2} W (S5200-ON sheet as quoted "
                    f"in DCI-232; not re-read). The ratio is a property "
                    f"of the leaf, not of the spine: the spine decides "
                    f"how many such leaves there can be."
                ),
                technical=(
                    f"Serving: {down}G/{up}G = {r} per leaf, 50% of "
                    f"uplink per spine, {sp2} x 25G host ports. Spines "
                    f"2 x {TYPICAL_WATTS} W typical (quoted, not re-read)."
                ),
                expert=f"{r} per leaf, {sp2} host ports, 2 spines, {w2} W typ (quoted).",
            ),
            active_regions=[*ab, *first, SERVERS],
            elapsed_seconds=10_800,
            **c(("up", "up", "absent", "absent"), n2),
        ),
        RowState(
            step=4,
            phase="reload",
            label=f"Spine B reloads: every leaf has {two.up_gbps_one_down} Gb/s up, {r2}",
            description=L(
                novice=(
                    f"A day later spine B restarts for a software update. "
                    f"Every leaf had half of its uplinks on B, so every "
                    f"leaf now has {two.up_gbps_one_down} gigabits going "
                    f"up instead of {up}. The sum goes from {r} to {r2}. "
                    f"No server is cut off: each still has "
                    f"{paths_per_server(1, two.links)} cables up, all to "
                    f"spine A. But the whole row is squeezed through "
                    f"half the room until B is back. With one spine "
                    f"instead of two there would have been no A, and all "
                    f"{sp2} server ports would have lost the other racks."
                ),
                plain=(
                    f"Spine B reloads for an upgrade. Each leaf loses the "
                    f"{two.links} links it had to B and is left with "
                    f"{two.up_gbps_one_down} Gb/s up: {r2}. Every server "
                    f"still has {paths_per_server(1, two.links)} links "
                    f"out through spine A, so nothing is cut off, but "
                    f"every rack has half its uplink. A fabric with one "
                    f"spine would have cut all {sp2} server ports off "
                    f"from the other racks."
                ),
                standard=(
                    f"Spine B reloads to activate a new image. Its "
                    f"sessions drop and every leaf withdraws those "
                    f"paths: uplink per leaf {two.links} x 100 = "
                    f"{two.up_gbps_one_down} Gb/s, {down:,} / "
                    f"{two.up_gbps_one_down} = {r2}. Uplinks per server "
                    f"fall from {paths_per_server(2, two.links)} to "
                    f"{paths_per_server(1, two.links)} and server ports "
                    f"cut off stays 0. With two spines, one spine is "
                    f"{two.share_lost_pct:.0f}% of every leaf's uplink. "
                    f"The single-spine column is the same leaves under "
                    f"one spine, the one that reloads: {sp2} ports cut "
                    f"off from other racks."
                ),
                technical=(
                    f"Spine B reload: per-leaf uplink "
                    f"{two.up_gbps_one_down}G, {r2}; "
                    f"{paths_per_server(1, two.links)} uplinks per host, "
                    f"0 ports isolated. One of two spines = "
                    f"{two.share_lost_pct:.0f}% of leaf uplink. Single "
                    f"spine: {sp2} ports isolated."
                ),
                expert=f"B reloading: {r2}, 0 cut off; single spine {sp2} cut off.",
            ),
            active_regions=["spine-a", *first, SERVERS],
            elapsed_seconds=t_reload,
            cycle_cost=6,
            **c(("up", "reloading", "absent", "absent"), n2),
        ),
        RowState(
            step=5,
            phase="rejoin",
            label=f"Spine B is back: {r} again",
            description=L(
                novice=(
                    f"Spine B has finished restarting. Its cables come "
                    f"back into use one agreement at a time, and every "
                    f"leaf is back to {up} gigabits going up: {r}. The "
                    f"update cost the row half its room between racks "
                    f"for a quarter of an hour, and cut nobody off."
                ),
                plain=(
                    f"Spine B returns and its sessions re-establish. "
                    f"Each leaf is back to {up} Gb/s of uplink, {r}, "
                    f"and each server to "
                    f"{paths_per_server(2, two.links)} links out."
                ),
                standard=(
                    f"Spine B rejoins; its {n2 * two.links} sessions "
                    f"come back and the leaves use both spines again. "
                    f"Per leaf {up} Gb/s up, {r}; "
                    f"{paths_per_server(2, two.links)} uplinks per "
                    f"server. The reload cost half of every leaf's "
                    f"uplink for its length and no server port. The "
                    f"timings are illustrative."
                ),
                technical=(
                    f"B back: {n2 * two.links} sessions restored, {r}, "
                    f"{paths_per_server(2, two.links)} uplinks per host. "
                    f"Cost: 50% leaf uplink for the reload window."
                ),
                expert=f"B back: {r}, {paths_per_server(2, two.links)} uplinks per host.",
            ),
            active_regions=[*ab, *first, SERVERS],
            elapsed_seconds=t_reload + 900,
            **c(("up", "up", "absent", "absent"), n2),
        ),
        RowState(
            step=6,
            phase="grow",
            label=f"Two more spines: one link per leaf per spine, {SPINE_PORTS - n2} ports free on each",
            description=L(
                novice=(
                    f"The row needs more racks, and the two spines are "
                    f"full. So two more spines go in, C and D. Each leaf "
                    f"still has only {LEAF_UPLINKS} cables up, so they "
                    f"are re-plugged: one to each of the four spines "
                    f"instead of two to each of two. A leaf's sum has "
                    f"not changed. It is still {up} going up and {r}. "
                    f"What changed is the spines: each now receives one "
                    f"cable from each of the {n2} leaves, so "
                    f"{SPINE_PORTS - n2} of its {SPINE_PORTS} ports are "
                    f"free. Twice the spines made room for twice the "
                    f"racks, without making any rack faster."
                ),
                plain=(
                    f"Spines C and D are added and every leaf is "
                    f"re-cabled to {four.links} link per spine. A leaf "
                    f"still has {LEAF_UPLINKS} x 100 = {up} Gb/s up, "
                    f"{r}. Each spine now uses {n2} of its "
                    f"{SPINE_PORTS} ports and has {SPINE_PORTS - n2} "
                    f"free. Four spines draw about {w4} W at the typical "
                    f"figure (quoted, not re-read)."
                ),
                standard=(
                    f"Spines C and D are installed and each leaf moves "
                    f"one of its two links on A and one on B across to "
                    f"them: {four.links} link per leaf per spine. The "
                    f"leaf's budget is unchanged ({down:,} / {up} = "
                    f"{r}). Each spine now terminates {n2} x "
                    f"{four.links} = {n2} links, {SPINE_PORTS - n2} "
                    f"free, and uplinks per server rise to "
                    f"{paths_per_server(4, four.links)}. Typical spine "
                    f"power is 4 x {TYPICAL_WATTS} = {w4} W (quoted, "
                    f"not re-read). Moved one link at a time, a leaf "
                    f"never has fewer than three of its four uplinks; "
                    f"the re-cabling order is illustrative."
                ),
                technical=(
                    f"C and D added; leaves re-cabled 2+2 -> 1+1+1+1. "
                    f"Per leaf still {up}G, {r}. {n2}/{SPINE_PORTS} "
                    f"ports per spine, "
                    f"{paths_per_server(4, four.links)} uplinks per "
                    f"host, 4 x {TYPICAL_WATTS} = {w4} W typical "
                    f"(quoted)."
                ),
                expert=f"4 spines, 1 link each: {r}, {n2}/{SPINE_PORTS} ports per spine.",
            ),
            active_regions=[*abcd, *first],
            elapsed_seconds=t_grow,
            cycle_cost=4,
            **c(("up", "up", "up", "up"), n2),
        ),
        RowState(
            step=7,
            phase="fill",
            label=f"{n4 - n2} more leaves join: {n4} leaves, {sp4:,} server ports, spines full again",
            description=L(
                novice=(
                    f"Eight more racks are cabled in, {n4 - n2} more "
                    f"leaves. Each brings one cable to each spine, and "
                    f"the free ports fill up. Now every spine has "
                    f"{SPINE_PORTS} of {SPINE_PORTS} ports in use again, "
                    f"and the row has {n4} leaves and {sp4:,} server "
                    f"ports: exactly twice what two spines held. Each "
                    f"leaf is still {r}. That is the whole rule for a "
                    f"spine like this one. Its {SPINE_PORTS} ports "
                    f"divided by the cables each leaf gives it is how "
                    f"many leaves there can be."
                ),
                plain=(
                    f"{n4 - n2} more leaves join, one link to each "
                    f"spine. Each spine is at {SPINE_PORTS} of "
                    f"{SPINE_PORTS} ports again. The row has {n4} leaves "
                    f"({four.pairs} pairs) and {sp4:,} server ports, "
                    f"twice what two spines held, at the same {r}."
                ),
                standard=(
                    f"Eight more VLT pairs are cabled, {four.links} link "
                    f"per leaf per spine: {n4} x {four.links} = "
                    f"{SPINE_PORTS} of {SPINE_PORTS} ports on every "
                    f"spine. Four spines hold {SPINE_PORTS} / "
                    f"{four.links} = {n4} leaves ({four.pairs} pairs), "
                    f"{n4} x 48 = {sp4:,} server ports at 25 GbE, at "
                    f"the same {r} per leaf. Doubling the spines "
                    f"doubled the leaves because it halved the ports "
                    f"each leaf takes on one spine."
                ),
                technical=(
                    f"{n4} leaves x {four.links} link = {SPINE_PORTS}/"
                    f"{SPINE_PORTS} per spine. max_leaves(4) = {n4}, "
                    f"{sp4} host ports, {r} unchanged."
                ),
                expert=f"{n4} leaves, {sp4} host ports, {SPINE_PORTS}/{SPINE_PORTS} per spine, {r}.",
            ),
            active_regions=[*abcd, *later, SERVERS],
            elapsed_seconds=t_grow + 14_400,
            cycle_cost=4,
            **c(("up", "up", "up", "up"), n4),
        ),
        RowState(
            step=8,
            phase="fail",
            label=f"Spine C fails: every leaf has {four.up_gbps_one_down} Gb/s up, {r4}",
            description=L(
                novice=(
                    f"Months later spine C fails outright. Every leaf "
                    f"had one of its four cables on C, so every leaf "
                    f"loses a quarter of its way up: "
                    f"{four.up_gbps_one_down} gigabits instead of {up}, "
                    f"and the sum is {r4}. Compare that with the "
                    f"restart earlier. With two spines, losing one cost "
                    f"half and the sum went to {r2}. With four, losing "
                    f"one costs a quarter. The number of spines did not "
                    f"change how fast a rack is on a good day. It "
                    f"changed how bad a bad day is. No server is cut "
                    f"off; each still has "
                    f"{paths_per_server(3, four.links)} cables up."
                ),
                plain=(
                    f"Spine C fails. Each leaf loses the one link it "
                    f"had there and keeps {four.up_gbps_one_down} Gb/s "
                    f"of uplink: {r4}, where the same loss with two "
                    f"spines gave {r2}. Each server still has "
                    f"{paths_per_server(3, four.links)} links out. "
                    f"Under a single spine all {sp4:,} server ports "
                    f"would be cut off from the other racks."
                ),
                standard=(
                    f"Spine C fails. Every leaf withdraws its one path "
                    f"through it: uplink per leaf 3 x 100 = "
                    f"{four.up_gbps_one_down} Gb/s, {down:,} / "
                    f"{four.up_gbps_one_down} = {r4}. With four spines "
                    f"one spine is {four.share_lost_pct:.0f}% of every "
                    f"leaf's uplink, against "
                    f"{two.share_lost_pct:.0f}% with two ({r2}). "
                    f"Uplinks per server "
                    f"{paths_per_server(3, four.links)}, server ports "
                    f"cut off 0; the single-spine column reads "
                    f"{sp4:,}. The spine count sets what survives one "
                    f"failure, not the ratio on a good day."
                ),
                technical=(
                    f"Spine C down: per-leaf uplink "
                    f"{four.up_gbps_one_down}G, {r4} (vs {r2} for 1 of "
                    f"2). {paths_per_server(3, four.links)} uplinks per "
                    f"host, 0 isolated; single spine {sp4} isolated."
                ),
                expert=f"C failed: {r4} (2 spines: {r2}), 0 cut off.",
            ),
            active_regions=["spine-a", "spine-b", "spine-d", *every, SERVERS],
            elapsed_seconds=t_fail,
            cycle_cost=6,
            **c(("up", "up", "failed", "up"), n4),
        ),
        RowState(
            step=9,
            phase="steady",
            label=f"Spine C replaced: {n4} leaves at {r} on four spines",
            description=L(
                novice=(
                    f"Spine C has been replaced and its cables are in "
                    f"use again. The row is whole: {n4} leaves, {sp4:,} "
                    f"server ports, every leaf at {r}. Two things "
                    f"decided all of it. The ports on a spine, "
                    f"{SPINE_PORTS}, decided how many leaves there "
                    f"could be: {n2} on two spines, {n4} on four. The "
                    f"number of spines decided how much a leaf lost "
                    f"when one stopped: half, or a quarter. No server "
                    f"was cut off at any point."
                ),
                plain=(
                    f"Spine C is replaced. {n4} leaves, {sp4:,} server "
                    f"ports, {r} per leaf, "
                    f"{paths_per_server(4, four.links)} links out per "
                    f"server. Across the trace the spine's "
                    f"{SPINE_PORTS} ports set the number of leaves "
                    f"({n2}, then {n4}) and the number of spines set "
                    f"the cost of losing one ({r2}, then {r4})."
                ),
                standard=(
                    f"Spine C is replaced and its sessions return: "
                    f"{n4} leaves at {r}, {sp4:,} server ports, "
                    f"{paths_per_server(4, four.links)} uplinks per "
                    f"server. The ledger: {SPINE_PORTS} ports held "
                    f"{n2} leaves on two spines and {n4} on four, at "
                    f"the same {r}; one spine away was {r2} with two "
                    f"and {r4} with four; server ports cut off was 0 "
                    f"on every step. Four spines draw 4 x "
                    f"{TYPICAL_WATTS} = {w4} W typical against {w2} W "
                    f"for two (quoted, not re-read)."
                ),
                technical=(
                    f"Whole: {n4} leaves, {r}, "
                    f"{paths_per_server(4, four.links)} uplinks per "
                    f"host. Leaves {n2} -> {n4} for 2 -> 4 spines; "
                    f"N-1 ratio {r2} -> {r4}; 0 isolated throughout; "
                    f"{w2} -> {w4} W typical (quoted)."
                ),
                expert=f"{n4} leaves, {r}; N-1: {r2} (2 spines), {r4} (4). 0 cut off throughout.",
            ),
            active_regions=[*abcd, *every, SERVERS],
            elapsed_seconds=t_fail + 14_400,
            **c(("up", "up", "up", "up"), n4),
        ),
    ]
    assert [s.phase for s in states] == list(PHASES)
    assert max_leaves(2) == n2 and max_leaves(4) == n4
    return states
