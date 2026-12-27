"""Pure intent-lifecycle engine for SmartFabric Manager for SONiC.

``simulate()`` returns the deterministic trace of one fabric intent's life
on a two-spine, four-leaf fabric: switches racked and cabled, a blueprint
chosen, nine values stated, every switch's configuration derived, the
switches discovered, the cabling validated against the blueprint, a crossed
pair of cables caught and moved by hand, the validation re-run, and only
then the configuration pushed and the fabric brought up. Same purity rule
as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock and each ``IntentState``
is plain data.

The one idea is that the fabric is declared, not typed, so the engine keeps
the fabric as two tables and derives everything from them:

* each switch holds the lines **derived** for it (``derive_config``, a real
  function of the intent and the blueprint's wiring plan), the lines
  **pushed** to it, and any lines **typed** on it by a person.
  ``switchesConfiguredByHand`` counts switches with a typed line. Nothing in
  the trace types one, and the model refuses any value but 0;
* each link holds where the **blueprint** puts its far end, where the cable
  really is (**cabled**), and what the manager last read (**observed**). A
  link's status is the observed end compared with the blueprint's;
* ``push`` refuses unless every link has been read, every link matches, and
  the reading is still current (``deploy_allowed``). Moving a cable makes
  the reading stale, so a fix has to be read before it counts;
* ``miscabledLinksCarryingTraffic`` counts links that carry traffic while
  cabled somewhere the blueprint does not say. ``push_without_validation``
  is the counterfactual the tests run to show that the number would be 2
  without the gate.

What is sourced and what is this twin's reading (see README.md): blueprints,
user-defined copies, Create Infrastructure, Validate before Edit & Deploy,
switch discovery, zero-touch provisioning, "network cabling validation" and
the automatic RoCEv2 / PFC watchdog / DLB settings for GPU fabrics are from
Dell's spec sheet and blueprint guide. Reading neighbours over LLDP, the
gate that blocks a push on a mismatch, the stale state after a recable, the
derived lines themselves (pseudo-configuration, not SONiC syntax), the
choice of interface-based routing sessions, the fabric, every count and
every timing are illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY, LEAVES, RACKS, SPINES
from .leveling import L
from .models import IntentInfo, IntentState, LinkState, Stat, SwitchState
from .recable import plan_from_links

# --- the constants -----------------------------------------------------------

PHASES = (
    "racked", "blueprint", "intent", "derive", "discover", "validate",
    "recable", "revalidate", "deploy", "fabric", "operate",
)

SWITCHES: tuple[str, ...] = (*SPINES, *LEAVES)

FABRIC_NAME = "ai-backend"
BLUEPRINT_NAME = "GPU back end, 2-tier leaf and spine (user-defined copy, 2 spines x 4 leaves)"
SPINE_ASN = 65000
LEAF_ASN_BASE = 65100
LOOPBACK_POOL = "10.250.0"
NTP = "10.0.0.10"
DNS = "10.0.0.11"

#: The values the operator states: the whole of what a person types.
INTENT_VALUES: tuple[tuple[str, str], ...] = (
    ("Fabric name", FABRIC_NAME),
    ("Fabric type", "Layer 3 BGP, GPU back end"),
    ("Spines", str(len(SPINES))),
    ("Leaves", str(len(LEAVES))),
    ("Spine AS number", str(SPINE_ASN)),
    ("Leaf AS numbers from", str(LEAF_ASN_BASE + 1)),
    ("Loopback pool", f"{LOOPBACK_POOL}.0/24"),
    ("NTP server", NTP),
    ("DNS server", DNS),
)

#: The two blueprint links whose leaf ends were swapped when the racks were
#: cabled: the cable from spine 1 meant for leaf 4 went into leaf 3, and the
#: cable from spine 2 meant for leaf 3 went into leaf 4.
CROSSED_PAIR: tuple[str, str] = ("l3-s2", "l4-s1")

MANAGER_BLUEPRINTS = ["blueprint-builtin", "blueprint-user"]
OOB = "oob"


class DeployRefused(Exception):
    """Raised by ``push`` when the cabling has not been validated as matching."""


# --- the derivation ----------------------------------------------------------


def hostname(switch_id: str) -> str:
    return f"{FABRIC_NAME}-{switch_id}"


def derive_config(switch_id: str, ntp: str = NTP) -> list[str]:
    """The configuration lines for one switch, computed from the intent and
    the blueprint's wiring plan and from nothing else.

    Illustrative pseudo-configuration: the shape of what a fabric controller
    derives, not SONiC syntax and not Dell's output. Routing sessions are
    interface-based (the peer is whoever is on the other end of the cable),
    which is why a miscabled link would still come up.
    """
    role, n = switch_id.split("-")
    number = int(n)
    if role == "spine":
        loopback = f"{LOOPBACK_POOL}.{number}"
        asn = SPINE_ASN
    else:
        loopback = f"{LOOPBACK_POOL}.{10 + number}"
        asn = LEAF_ASN_BASE + number
    lines = [
        f"hostname {hostname(switch_id)}",
        f"loopback {loopback}/32",
        f"bgp as {asn}",
        f"bgp router-id {loopback}",
        f"ntp server {ntp}",
        f"dns server {DNS}",
        # Dell's spec sheet: SFM configures these for a GPU fabric by default.
        "qos: RoCEv2 lossless class",
        "qos: PFC watchdog on",
        "load balancing: dynamic (DLB)",
    ]
    for link in ANATOMY.links:
        if role == "spine" and link.spine == switch_id:
            lines.append(
                f"port {link.spine_port}: to {hostname(link.leaf)} {link.leaf_port}"
            )
            lines.append(f"port {link.spine_port}: bgp peer on interface, external AS")
        if role == "leaf" and link.leaf == switch_id:
            lines.append(
                f"port {link.leaf_port}: to {hostname(link.spine)} {link.spine_port}"
            )
            lines.append(f"port {link.leaf_port}: bgp peer on interface, external AS")
    if role == "leaf":
        lines.append(
            f"ports Eth1/9-Eth1/16: GPU rack {number}, from the blueprint's device inventory"
        )
    return lines


INTENT_INFO = IntentInfo(
    name=FABRIC_NAME,
    blueprint=BLUEPRINT_NAME,
    values=[Stat(label=k, value=v) for k, v in INTENT_VALUES],
    configs={sw: derive_config(sw) for sw in SWITCHES},
)


# --- the fabric as two tables ------------------------------------------------


def new_fabric(*, miscabled: bool = True) -> dict:
    """Six switches and eight cables. With ``miscabled`` the leaf ends of
    ``CROSSED_PAIR`` are swapped, as they are in the trace."""
    links = []
    for bp in ANATOMY.links:
        links.append({
            "id": bp.id, "leaf": bp.leaf, "leaf_port": bp.leaf_port,
            "bp_spine": bp.spine, "bp_port": bp.spine_port,
            "cabled_spine": bp.spine, "cabled_port": bp.spine_port,
            "obs_spine": None, "obs_port": None,
            "configured": False, "carrying": False,
        })
    if miscabled:
        a, b = (next(l for l in links if l["id"] == i) for i in CROSSED_PAIR)
        # Swapping two leaf ends means each leaf port now holds the cable
        # that runs to the other one's spine port.
        a["cabled_spine"], a["cabled_port"], b["cabled_spine"], b["cabled_port"] = (
            b["cabled_spine"], b["cabled_port"], a["cabled_spine"], a["cabled_port"],
        )
    return {
        "switches": {
            sw: {"discovered": False, "derived": [], "pushed": [], "typed": []}
            for sw in SWITCHES
        },
        "links": links,
        "reading_current": False,
        "cables_moved": 0,
    }


def is_miscabled(link: dict) -> bool:
    """The cable is not where the blueprint puts it. The twin's view."""
    return (link["cabled_spine"], link["cabled_port"]) != (link["bp_spine"], link["bp_port"])


def link_status(link: dict) -> str:
    """The manager's verdict on one link, from its last reading."""
    if link["obs_spine"] is None:
        return "unread"
    seen = (link["obs_spine"], link["obs_port"])
    return "match" if seen == (link["bp_spine"], link["bp_port"]) else "mismatch"


def derive_all(fabric: dict) -> None:
    for sw, row in fabric["switches"].items():
        row["derived"] = derive_config(sw)


def discover(fabric: dict) -> None:
    for row in fabric["switches"].values():
        row["discovered"] = True


def read_cabling(fabric: dict) -> None:
    """One validation pass: record, for every link, the neighbour its leaf
    port actually sees. This is the manager's only way to learn where a
    cable goes."""
    for link in fabric["links"]:
        link["obs_spine"] = link["cabled_spine"]
        link["obs_port"] = link["cabled_port"]
    fabric["reading_current"] = True


def deploy_allowed(fabric: dict) -> bool:
    """The gate: every switch found, every link read and matching, and the
    reading taken since the last time anyone touched a cable."""
    return (
        fabric["reading_current"]
        and all(row["discovered"] and row["derived"] for row in fabric["switches"].values())
        and all(link_status(link) == "match" for link in fabric["links"])
    )


def move_crossed_cables(fabric: dict) -> int:
    """A person puts every miscabled leaf end where the blueprint says.
    Returns how many cable ends moved. The manager's reading is now out of
    date, whatever it said before."""
    moved = 0
    for link in fabric["links"]:
        if is_miscabled(link):
            link["cabled_spine"], link["cabled_port"] = link["bp_spine"], link["bp_port"]
            moved += 1
    if moved:
        fabric["reading_current"] = False
        fabric["cables_moved"] += moved
    return moved


def _write(fabric: dict) -> None:
    for row in fabric["switches"].values():
        row["pushed"] = list(row["derived"])
    for link in fabric["links"]:
        link["configured"] = True


def push(fabric: dict) -> None:
    """Send every switch the lines derived for it. Refuses unless the gate
    is open."""
    if not deploy_allowed(fabric):
        raise DeployRefused("cabling not validated as matching the blueprint")
    _write(fabric)


def push_without_validation(fabric: dict) -> None:
    """The counterfactual, used by the tests and never by ``simulate``: what
    a controller with no cabling check would do."""
    _write(fabric)


def bring_up(fabric: dict) -> None:
    """Routing sessions form on every link configured at both ends. They are
    interface-based, so a session forms with whoever is on the cable: a
    miscabled link comes up like any other."""
    for link in fabric["links"]:
        link["carrying"] = link["configured"]


def leaves_isolated_by_one_spine_loss(fabric: dict) -> set[str]:
    """Leaves whose every cable lands on the same spine: lose that spine and
    the rack is cut off."""
    reach: dict[str, set[str]] = {}
    for link in fabric["links"]:
        reach.setdefault(link["leaf"], set()).add(link["cabled_spine"])
    return {leaf for leaf, spines in reach.items() if len(spines) < len(SPINES)}


def miscabled_links_carrying(fabric: dict) -> int:
    return sum(1 for link in fabric["links"] if link["carrying"] and is_miscabled(link))


def validation_cost(fabric: dict, *, cold: bool) -> int:
    """UI dwell for a validation pass: one tick per link compared, plus, on
    the first pass, one per switch while its neighbour table fills for the
    first time after boot."""
    return len(fabric["links"]) + (len(fabric["switches"]) if cold else 0)


def deploy_cost(fabric: dict) -> int:
    """UI dwell for the push: one tick per switch written."""
    return len(fabric["switches"])


# --- the trace ---------------------------------------------------------------


def simulate() -> list[IntentState]:
    """The full deterministic trace of one fabric intent, as pure data."""
    fabric = new_fabric(miscabled=True)
    flags = {"blueprint": False, "intent": False}
    states: list[IntentState] = []

    def snapshot(
        phase: str, label: str, description: str, active: list[str],
        elapsed: int, cycle_cost: int = 1, recabling: bool = False,
    ) -> None:
        links = [
            LinkState(
                id=l["id"], leaf=l["leaf"], leaf_port=l["leaf_port"],
                blueprint_spine=l["bp_spine"], blueprint_port=l["bp_port"],
                cabled_spine=l["cabled_spine"], cabled_port=l["cabled_port"],
                observed_spine=l["obs_spine"], observed_port=l["obs_port"],
                status=link_status(l), configured=l["configured"],
                carrying=l["carrying"],
            )
            for l in fabric["links"]
        ]
        switches = []
        for sw, row in fabric["switches"].items():
            derived = set(row["derived"])
            on_switch = [*row["pushed"], *row["typed"]]
            switches.append(SwitchState(
                id=sw, name=hostname(sw),
                role="spine" if sw in SPINES else "leaf",
                discovered=row["discovered"],
                lines_derived=len(row["derived"]),
                lines_pushed=len(row["pushed"]),
                lines_typed=sum(1 for line in on_switch if line not in derived),
                configured=bool(row["pushed"]) and row["pushed"] == row["derived"],
            ))
        read = all(l.status != "unread" for l in links)
        mismatched = sum(1 for l in links if l.status == "mismatch")
        if not read:
            status = "not-run"
        elif not fabric["reading_current"]:
            status = "stale"
        else:
            status = "failed" if mismatched else "passed"
        states.append(IntentState(
            step=len(states), phase=phase, label=label, description=description,
            active_regions=active, switches=switches, links=links,
            blueprint_chosen=flags["blueprint"], intent_declared=flags["intent"],
            operator_inputs=len(INTENT_VALUES) if flags["intent"] else 0,
            config_lines_derived=sum(s.lines_derived for s in switches),
            config_lines_pushed=sum(s.lines_pushed for s in switches),
            switches_discovered=sum(1 for s in switches if s.discovered),
            switches_configured=sum(1 for s in switches if s.configured),
            switches_configured_by_hand=sum(1 for s in switches if s.lines_typed),
            validation_status=status,
            links_matching=sum(1 for l in links if l.status == "match") if read else None,
            links_mismatched=mismatched if read else None,
            links_actually_miscabled=sum(1 for l in fabric["links"] if is_miscabled(l)),
            deploy_allowed=deploy_allowed(fabric),
            links_carrying_traffic=sum(1 for l in links if l.carrying),
            miscabled_links_carrying_traffic=miscabled_links_carrying(fabric),
            cables_moved_by_hand=fabric["cables_moved"],
            leaves_one_failure_from_isolation=len(leaves_isolated_by_one_spine_loss(fabric)),
            elapsed_minutes=elapsed, cycle_cost=cycle_cost,
            # DCI-159: the plan is computed from the reading the manager holds
            # (observed_*), which the recable step has not refreshed.
            recabling_plan=plan_from_links(links) if recabling else None,
        ))

    all_switches = list(SWITCHES)
    racks = list(RACKS)
    total_lines = sum(len(derive_config(sw)) for sw in SWITCHES)
    n_links = len(fabric["links"])

    # 0 — racked
    snapshot(
        "racked", "Six switches racked and cabled, nothing declared",
        L(
            novice=(
                "Six network switches have been bolted into racks, plugged "
                "into power, and joined by eight cables. Two are spines, "
                "the switches at the top that only connect other switches. "
                "Four are leaves, each sitting above a rack of servers. "
                "None of them has any settings yet, so nothing can travel "
                "between the racks. The cables were plugged in by hand from "
                "a printed plan, and two of them ended up in the wrong "
                "sockets. Nobody knows that. The management program on the "
                "left has not been told anything, so every count is zero."
            ),
            plain=(
                "Two spine switches and four leaf switches are racked, "
                "powered and cabled, with no configuration. The eight "
                "leaf-to-spine cables were plugged in by hand, and two "
                "were swapped between racks 3 and 4. Nothing has noticed. "
                "The manager has no blueprint and no intent yet, and every "
                "counter reads zero."
            ),
            standard=(
                "Two spines and four leaves are racked, powered and "
                "cabled; none carries a fabric configuration. The eight "
                "leaf-to-spine cables were run by hand from a wiring "
                "plan, and the leaf ends of two were swapped between "
                "racks 3 and 4, so leaf 3 has both uplinks on spine 1 and "
                "leaf 4 has both on spine 2. Nothing has read the "
                "switches, so nothing knows. The manager holds no "
                "blueprint and no intent."
            ),
            technical=(
                "6 switches at factory state, 8 fabric cables run. Leaf "
                "ends of l3-s2 and l4-s1 are swapped: leaf-3 -> spine-1 "
                "x2, leaf-4 -> spine-2 x2. No discovery, no blueprint, no "
                "intent. linksActuallyMiscabled 2 is the twin's view "
                "only; the manager's link columns are unread."
            ),
            expert=(
                "2x4 racked, unconfigured. Crossed pair at leaves 3/4, "
                "unobserved. Manager empty."
            ),
        ),
        all_switches, elapsed=0,
    )

    # 1 — blueprint
    flags["blueprint"] = True
    snapshot(
        "blueprint", "A blueprint is chosen and copied",
        L(
            novice=(
                "A person opens the management program and picks a "
                "blueprint. A blueprint is a ready-made design for a "
                "network: how many switches, what kind, and exactly which "
                "socket on each switch is cabled to which socket on "
                "another. Dell supplies a set of them. This one is for the "
                "private network that links servers full of graphics "
                "processors. The person changes it to fit a small site, "
                "two spines and four leaves. The program saves the changed "
                "version as a new blueprint and leaves Dell's original "
                "alone. Nothing has been sent to any switch."
            ),
            plain=(
                "The operator picks one of Dell's built-in blueprints, a "
                "leaf-and-spine design for a GPU back-end network, and "
                "edits it down to two spines and four leaves. The manager "
                "saves the edit as a user-defined blueprint and keeps the "
                "original unchanged. The blueprint includes the wiring "
                "plan: which port connects to which. No switch has been "
                "contacted."
            ),
            standard=(
                "The operator picks a built-in blueprint, a two-tier "
                "leaf-and-spine design for a GPU back-end fabric, and "
                "edits it to two spines and four leaves. Dell's guide "
                "says a modified blueprint becomes a user-defined one and "
                "the original stays untouched; GPU blueprints are edited "
                "by exporting a workbook and importing it again. The copy "
                "carries the wiring plan the rest of the trace is held "
                "to: one link from every leaf to every spine, port by "
                "port. No switch has been contacted."
            ),
            technical=(
                "Built-in 2-tier GPU blueprint exported, trimmed to 2 "
                "spines x 4 leaves, re-imported as user-defined; original "
                "retained. Workbook sheets carry nodes, breakouts, "
                "fabrics, networks, downlinks and the device/NIC "
                "inventory, hence the 8-link wiring plan. No OOB traffic "
                "yet. Dell's smallest listed leaf-and-spine GPU blueprint "
                "is 512 GPUs; this size is illustrative."
            ),
            expert=(
                "User-defined copy of the 2-tier GPU blueprint, 2x4, 8 "
                "planned links. Original kept."
            ),
        ),
        MANAGER_BLUEPRINTS, elapsed=5,
    )

    # 2 — intent
    flags["intent"] = True
    snapshot(
        "intent", "The intent is stated: nine values",
        L(
            novice=(
                "Now the person fills in the blanks the blueprint leaves "
                "open. There are nine: a name for the network, its type, "
                "how many spines and leaves, three numbers that the "
                "switches use to identify themselves to each other, and "
                "the addresses of a clock server and a name server. That "
                "is everything a human types in this whole story. Notice "
                "what was not typed: nothing about any single switch. The "
                "nine values describe the network as a whole. This "
                "description is what the twin calls the intent."
            ),
            plain=(
                "The operator creates the infrastructure from the "
                "blueprint by stating nine values: the fabric's name and "
                "type, the spine and leaf counts, the routing numbers, an "
                "address pool, and the time and name servers. That is the "
                "whole of the manual input. None of the nine is a setting "
                "for one particular switch. The twin calls the blueprint "
                "plus these values the intent."
            ),
            standard=(
                "The operator creates an infrastructure from the "
                "blueprint, which is where the fabric-wide values go. "
                "Dell's guide names the fabric name, BGP autonomous "
                "system numbers, addresses, NTP and DNS among the "
                "editable details. Here there are nine. operatorInputs "
                "goes to 9 and never moves again. None of the nine is "
                "addressed to a switch: they describe the fabric, and "
                "the blueprint plus these values is what this twin calls "
                "the intent."
            ),
            technical=(
                "Create Infrastructure on the user-defined blueprint: "
                "name, type (L3 BGP, GPU back end), 2 spines, 4 leaves, "
                "spine AS 65000, leaf AS from 65101, loopback pool "
                "10.250.0.0/24, NTP, DNS. operatorInputs = 9, constant "
                "from here. No per-device field among them. Values are "
                "illustrative."
            ),
            expert="Infrastructure created: 9 fabric-wide values, 0 per-switch. Intent = blueprint + values.",
        ),
        ["blueprint-user", "intent"], elapsed=15,
    )

    # 3 — derive
    derive_all(fabric)
    snapshot(
        "derive", "Every switch's configuration is derived",
        L(
            novice=(
                "The program now does the part a person would otherwise "
                "do by hand. From the nine values and the blueprint it "
                f"works out the settings for each of the six switches: {total_lines} "
                "lines in all. Each switch gets a name, an address, an "
                "identity number, and a pair of lines for every cable the "
                "blueprint says it has. Because this is a network for "
                "graphics-processor servers, the program also adds the "
                "settings that stop such a network from dropping data. "
                "You can read every line in the table under the map. None "
                "of it has been sent anywhere. It is a plan so far."
            ),
            plain=(
                f"The manager computes the configuration for all six "
                f"switches from the intent: {total_lines} lines from nine values. "
                "Each switch gets a hostname, a loopback address, a "
                "routing identity and a stanza for every cable in the "
                "wiring plan, plus the lossless-Ethernet settings a GPU "
                "network needs. The lines are listed under the map. "
                "Nothing has been pushed; the switches are still blank."
            ),
            standard=(
                "The manager derives each switch's configuration from "
                f"the intent and the wiring plan: {total_lines} lines for six "
                "switches, from nine stated values. Hostnames, loopbacks "
                "and AS numbers come from the pools; each cabled port "
                "gets a description naming its blueprinted neighbour and "
                "a routing session; and, as Dell's spec sheet says SFM "
                "does for GPU fabrics, RoCEv2, the PFC watchdog and "
                "dynamic load balancing are added unasked. The port "
                "stanzas assume the cables are where the blueprint puts "
                "them. Nothing is pushed: configLinesPushed is 0."
            ),
            technical=(
                f"derive_config per switch: 17 lines per spine, 14 per "
                f"leaf, {total_lines} total; pure function of the intent and "
                "anatomy.links. Interface-based eBGP sessions, so a "
                "session would form with whatever is on the cable. "
                "RoCEv2 / PFC watchdog / DLB per Dell's GPU-fabric "
                "default. Pseudo-configuration, not SONiC syntax. "
                "Pushed 0."
            ),
            expert=f"9 inputs -> {total_lines} derived lines, 6 switches. Nothing pushed.",
        ),
        ["intent", "derive"], elapsed=16,
    )

    # 4 — discover
    discover(fabric)
    snapshot(
        "discover", "Six switches discovered over the management network",
        L(
            novice=(
                "The program goes looking for the switches. It reaches "
                "them over the thin strip in the middle of the map: a "
                "separate network that connects to a dedicated management "
                "socket on each switch and carries nothing else. All six "
                "answer, and the program lists them with their models "
                "and software versions. A brand-new switch can also "
                "fetch its own software and first settings from this "
                "network when it is first switched on, which Dell calls "
                "zero-touch provisioning. The program now knows the "
                "switches exist. It does not yet know how they are "
                "cabled to each other."
            ),
            plain=(
                "The manager discovers the six switches over the "
                "out-of-band management network, which connects only to "
                "each switch's management port. It records each one in "
                "its inventory. New switches can load their software and "
                "initial settings by zero-touch provisioning. At this "
                "point the manager knows which switches exist and "
                "nothing about the cables between them."
            ),
            standard=(
                "The manager discovers the six switches over the "
                "out-of-band management network and adds them to its "
                "inventory. Dell's spec sheet lists discovery of "
                "PowerSwitch S and Z series running Enterprise SONiC 4.3 "
                "or later, manual addition, and zero-touch provisioning "
                "(ZTP), in which a factory-fresh switch pulls its image "
                "and first configuration from the network. The inventory "
                "says what exists. It says nothing yet about which port "
                "is cabled to which: every link is still unread."
            ),
            technical=(
                "OOB discovery: 6/6 in inventory, matched to blueprint "
                "roles. ZTP available for image and day-0 settings. "
                "Fabric ports are up at layer 1 but unconfigured. Link "
                "table: observed columns null, status unread, "
                "validationStatus not-run, deployAllowed false."
            ),
            expert="6/6 discovered over OOB. Links unread; gate shut.",
        ),
        ["validate", OOB, *all_switches], elapsed=30,
    )

    # 5 — validate (the longest stage)
    read_cabling(fabric)
    snapshot(
        "validate", "Cabling validated against the blueprint: two links are crossed",
        L(
            novice=(
                "This is the step the whole design depends on. Before "
                "sending a single setting, the program asks every switch "
                "the same question about every socket: what is plugged "
                "into you? It then compares the answers with the "
                "blueprint, one cable at a time. Six cables are where "
                "they should be. Two are not: they were swapped between "
                "racks 3 and 4. The effect is that leaf 3 is connected "
                "twice to spine 1 and not at all to spine 2, and leaf 4 "
                "the other way round. Everything would still appear to "
                "work, but if either spine failed, a whole rack would be "
                "cut off. The program refuses to go further. It takes the "
                "longest of any step because it reads every switch."
            ),
            plain=(
                "The manager reads from every switch which neighbour each "
                "port sees and compares the result with the blueprint. "
                "Six links match. Two do not: the cables to leaf 3 and "
                "leaf 4 were swapped, so each of those leaves has both "
                "uplinks on a single spine. The network would still come "
                "up, but one spine failure would isolate a rack. The "
                "manager reports the two links and does not deploy. This "
                "is the longest stage, because it is the only one that "
                "reads every port from scratch."
            ),
            standard=(
                "Cabling validation. The manager reads the neighbour on "
                "every fabric port and compares all eight links with the "
                "wiring plan. Six match. Two do not: leaf 3's second "
                "uplink lands on spine 1 where the blueprint says spine "
                "2, and leaf 4's first lands on spine 2. The derived "
                "sessions are interface-based and would come up on these "
                "cables, so the fabric would look deployed while two "
                "racks each hung from one spine. The gate stays shut and "
                "nothing is pushed. This is the longest stage: the first "
                "pass waits for six neighbour tables to fill and then "
                "compares every link. Dell lists network cabling "
                "validation as a feature; the neighbour-table mechanism "
                "and the hard gate are this twin's reading."
            ),
            technical=(
                f"Validation pass 1, cold: {n_links} links compared after 6 "
                "neighbour tables fill. match 6, mismatch 2 (l3-s2 "
                "observed spine-1 Eth1/4; l4-s1 observed spine-2 Eth1/3). "
                "leavesOneFailureFromIsolation 2. validationStatus "
                "failed, deployAllowed false, configLinesPushed 0. Max "
                "cycleCost. LLDP as the source of the reading is assumed, "
                "not documented by Dell."
            ),
            expert=(
                "8 links read: 6 match, 2 crossed (leaves 3/4 single-"
                "homed). Gate shut, 0 pushed. Longest stage."
            ),
        ),
        ["blueprint-user", "validate", OOB, *all_switches],
        elapsed=44, cycle_cost=validation_cost(fabric, cold=True),
    )

    # 6 — recable
    move_crossed_cables(fabric)
    snapshot(
        "recable", "Two cable ends moved by hand",
        L(
            novice=(
                "Here is the one thing the program cannot do. It can say "
                "which two cables are wrong and where each should go, "
                "but it has no hands. A technician walks to racks 3 and "
                "4, unplugs the two cable ends, and swaps them. On the "
                "map only the two leaf switches are lit: no part of the "
                "program is involved. Look at the counters. The cables "
                "are now right, but the program's own count of wrong "
                "links still says two. It has not looked again, so it "
                "does not know. Its earlier report is out of date, and "
                "it still will not send any settings."
            ),
            plain=(
                "A technician swaps the two cable ends at leaf 3 and "
                "leaf 4. This is manual work the manager cannot do; it "
                "could only say what was wrong. The cabling now matches "
                "the blueprint, but the manager's last reading still "
                "shows two mismatches. Its report is stale, and the "
                "deploy gate stays shut until it reads the switches "
                "again."
            ),
            standard=(
                "A technician moves two cable ends, at leaf 3 and leaf "
                "4. The manager named the fault and could not fix it: "
                "cablesMovedByHand goes to 2, the one manual act after "
                "the intent. The cables now match the blueprint, so the "
                "twin's own count, linksActuallyMiscabled, is 0. The "
                "manager's count is still 2, because it compares its "
                "last reading and has not taken a new one. The report is "
                "marked stale and the gate stays shut: a fix that has "
                "not been read is a claim. The DellOpenManageEnterprise twin "
                "makes the same point about firmware."
            ),
            technical=(
                "Leaf ends of l3-s2 and l4-s1 swapped back. cabled == "
                "blueprint on 8/8; observed unchanged, so linksMismatched "
                "2, validationStatus stale, deployAllowed false. No "
                "manager region and no OOB activity on this step. "
                "leavesOneFailureFromIsolation 0."
            ),
            expert="2 cable ends moved. Truth fixed, reading stale, gate still shut.",
        ),
        ["leaf-3", "leaf-4"], elapsed=59, cycle_cost=3, recabling=True,
    )

    # 7 — revalidate
    read_cabling(fabric)
    snapshot(
        "revalidate", "Validation re-run: eight of eight links match",
        L(
            novice=(
                "The program asks every switch the same question again: "
                "what is plugged into each socket? This time all eight "
                "answers agree with the blueprint. Only now does its "
                "count of wrong links fall to zero, and only now does it "
                "allow itself to send settings. It checked all eight "
                "cables again, not just the two that were moved, because "
                "a person fixing two cables can easily knock a third. "
                "This pass is quicker than the first, because the "
                "switches already have their lists of neighbours ready."
            ),
            plain=(
                "The manager runs validation again and reads all eight "
                "links, not only the two that were moved. Every link "
                "matches the blueprint. Its mismatch count drops to zero "
                "and the deploy gate opens. The pass is shorter than the "
                "first because the switches' neighbour tables are "
                "already populated."
            ),
            standard=(
                "The validation is re-run on a fresh reading of all "
                "eight links, since a recable can disturb more than it "
                "fixes. Eight of eight match. linksMismatched falls from "
                "2 to 0 here, one step after the cables themselves were "
                "right, and deployAllowed turns true for the first time. "
                "The pass is warm: the neighbour tables are already "
                "full, so it costs the comparison and not the wait."
            ),
            technical=(
                f"Validation pass 2, warm: {n_links}/{n_links} match, validationStatus "
                "passed, deployAllowed true. Full re-read, not a delta "
                f"on the two moved links. cycleCost {n_links} against the first "
                "pass's 14. Still 0 lines pushed."
            ),
            expert="Re-read 8/8 match. Gate open. Still nothing pushed.",
        ),
        ["blueprint-user", "validate", OOB, *all_switches],
        elapsed=67, cycle_cost=validation_cost(fabric, cold=False),
    )

    # 8 — deploy
    push(fabric)
    snapshot(
        "deploy", "Configuration pushed to six switches",
        L(
            novice=(
                "Now the program sends each switch its settings, over "
                "the management strip. Every line that arrives is one "
                f"the program worked out earlier: {total_lines} lines "
                f"planned, {total_lines} lines sent. The table under the map has a "
                "column for lines typed by a person on each switch, and "
                "it reads zero for all six. Nobody logged in to a "
                "switch. Nobody copied settings from one switch to the "
                "next and forgot to change a number. The count of "
                "switches set up by hand is zero, and the program's data "
                "model will not accept any other value."
            ),
            plain=(
                "The gate is open, so the manager pushes the derived "
                "configuration to all six switches over the management "
                f"network. Lines pushed equals lines derived, {total_lines} of "
                f"{total_lines}, and no switch holds a line that was typed by hand. "
                "Switches configured by hand is 0. The fabric ports are "
                "now configured, but no traffic is flowing yet."
            ),
            standard=(
                "With the gate open the manager pushes each switch the "
                "configuration derived for it. The ledger closes: "
                f"configLinesPushed equals configLinesDerived at {total_lines}, "
                "switch by switch, and linesTyped is 0 on all six, so "
                "switchesConfiguredByHand is 0. Dell's guide says the "
                "deploy window shows progress and status as it runs. "
                "Every link is now configured at both ends, on cables "
                "the manager has itself read. Sessions have not formed "
                "yet."
            ),
            technical=(
                f"push(): gate checked, then 6 switches written over OOB. "
                f"pushed == derived per switch ({total_lines} total); typed 0; "
                "switchesConfigured 6, switchesConfiguredByHand 0. Links "
                "configured 8/8, carrying 0. push() raises DeployRefused "
                "when the gate is shut, which the tests exercise on the "
                "failed and the stale reading."
            ),
            expert=f"{total_lines}/{total_lines} lines pushed to 6 switches, 0 typed. Links configured, not yet up.",
        ),
        ["derive", "deploy", OOB, *all_switches],
        elapsed=79, cycle_cost=deploy_cost(fabric),
    )

    # 9 — fabric
    bring_up(fabric)
    snapshot(
        "fabric", "Sessions up: the fabric carries traffic",
        L(
            novice=(
                "The switches start talking to each other across the "
                "eight cables and agree on routes. Traffic can now flow "
                "between the four racks of servers. Look at the left "
                "side of the map: nothing in the management program is "
                "lit, and neither is the management strip. The data "
                "goes from a rack up to its leaf, across a spine, and "
                "down to another rack. It never goes through the "
                "program. Every one of the eight working cables is one "
                "the program checked, so the count of wrong cables "
                "carrying traffic is zero. If either spine failed now, "
                "no rack would be cut off."
            ),
            plain=(
                "Routing sessions come up on all eight links and the "
                "fabric carries traffic between the racks. No manager "
                "block and no part of the management network is "
                "involved: packets go rack, leaf, spine, leaf, rack. "
                "All eight links in service match the blueprint, so "
                "miscabled links carrying traffic is 0, and every leaf "
                "reaches both spines."
            ),
            standard=(
                "Sessions form on all eight links and the racks can "
                "reach each other. No manager region is lit and neither "
                "is the management network: the manager built this and "
                "is not in it. miscabledLinksCarryingTraffic is 0, "
                "computed from the link table as links both carrying "
                "and miscabled. The engine's counterfactual, a push "
                "with no validation on the original cabling, puts that "
                "number at 2 with every session up. Each leaf now "
                "reaches both spines, so no single spine failure "
                "isolates a rack. The DellPowerSwitchZ9964F twin draws this "
                "manager as one small box beside its spines for the "
                "same reason."
            ),
            technical=(
                "8/8 interface eBGP sessions established; "
                "linksCarryingTraffic 8, miscabledLinksCarryingTraffic "
                "0, leavesOneFailureFromIsolation 0. Active set is "
                "spines, leaves and racks only. Counterfactual "
                "(push_without_validation + bring_up on the crossed "
                "cabling): 8 sessions up, 2 miscabled in service, 2 "
                "leaves single-homed."
            ),
            expert="8/8 sessions, 8 links in service, 0 miscabled. Manager off-path.",
        ),
        [*all_switches, *racks], elapsed=82,
    )

    # 10 — operate
    snapshot(
        "operate", "The manager watches; the intent stays",
        L(
            novice=(
                "The network is running and the program goes back to "
                "watching. It collects readings from the switches over "
                "the management strip, and it can later upgrade their "
                "software a few at a time or copy a failed switch's "
                "settings onto a replacement. It still does not carry "
                "any of the servers' data. The blueprint and the nine "
                "values are kept. If a second site needs the same "
                "network, the same blueprint can be used again. The "
                "final tally: nine values typed, two cable ends moved "
                "by a person, no switch set up by hand, and no wrong "
                "cable ever put into service."
            ),
            plain=(
                "The fabric runs and the manager monitors it over the "
                "management network. Dell lists telemetry, upgrades of "
                "one switch or the whole fabric with automatic "
                "rollback, and replacing a failed switch by restoring "
                "its configuration. The blueprint and the intent "
                "remain, so the same design can be deployed again "
                "elsewhere. Totals: nine values stated, two cable ends "
                "moved by hand, zero switches configured by hand, zero "
                "miscabled links in service."
            ),
            standard=(
                "The fabric carries traffic and the manager watches it "
                "over the management network: telemetry, and when "
                "needed the lifecycle work Dell's spec sheet lists, "
                "such as fabric-wide upgrades with rollback and "
                "replacing a faulty switch by restoring its "
                "configuration onto the new unit. The intent stays on "
                "record, which is what makes that restore possible and "
                "what lets one blueprint be deployed at several sites. "
                "Totals: 9 values stated, 2 cable ends moved by hand, 0 "
                "switches configured by hand, 0 miscabled links ever in "
                "service. The fabric, the counts and the timings are "
                "illustrative."
            ),
            technical=(
                "Steady state: monitor + OOB lit, data path unchanged. "
                "operatorInputs 9, cablesMovedByHand 2, "
                "switchesConfiguredByHand 0, "
                "miscabledLinksCarryingTraffic 0 on every step. Intent "
                "retained for switch replacement, backup/restore and "
                "repeat deployment. SC25-announced OME integration is "
                "not modelled."
            ),
            expert="Steady. 9 inputs, 2 cable moves, 0 hand-configured, 0 miscabled in service.",
        ),
        ["monitor", OOB, *all_switches, *racks], elapsed=90,
    )

    return states
