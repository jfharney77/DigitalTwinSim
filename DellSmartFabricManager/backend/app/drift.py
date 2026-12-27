"""A fix typed into a switch at night, and what the next push does to it.

Pure, like the engine: no IO, no timers, no randomness. It starts from the
finished fabric of ``simulate()`` (every switch holding ``derive_config``),
lets an engineer type one line on one leaf, has the manager read the switch,
applies one of three policies to the line, changes the intent (a new time
server) and pushes.

Two views, as the default trace does for cabling: ``linesDrifted`` is the
truth on the switches, ``linesDriftKnown`` is what the manager's last reading
showed. They differ while nobody has looked.

What is Dell's and what is this twin's:

* Dell's SFM user guide (releases 1.0.0 and 1.4.1) says settings SFM manages
  that are changed from the switch command line are overridden by the SFM
  configuration without warning, and lists ``shutdown`` among them. That is
  the ``overwrite`` policy. The guide pages opened do not say when the
  override happens; here it is the next push, which re-sends the switch's
  whole configuration (assumption).
* Dell's 2.2.1 guide has "View switch configuration drift": a person selects
  two local backups of a switch and views the difference. That is the read
  step. No automatic check or remediation is described on that page.
* ``adopt`` and ``flag`` are design choices; no Dell description of either
  was found.

The port, the flap, the times and the line are illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY, LEAVES, SPINES
from .engine import (
    NTP, OOB, SWITCHES, derive_config, hostname, new_fabric, read_cabling,
    link_status,
)
from .leveling import L
from .models import (
    DriftLine, DriftResponse, DriftState, DriftSwitchState, LinkState,
    PolicyInfo, ScenarioInfo, SourceLink,
)

HEALTHY = "healthy"
HAND_FIX = "hand-fix-at-night"
POLICIES: tuple[str, ...] = ("overwrite", "adopt", "flag")

LEAF = "leaf-2"
PORT_LINK = "l2-s1"          # leaf 2's uplink to spine 1
TYPED_LINE = "port Eth1/1: shutdown"
NEW_NTP = "10.0.0.12"
ADOPT_OWNER = "network on-call"
ADOPT_REASON = "Eth1/1 flapping; keep it down until the optic and cable are checked"

# --- the steps' prose ---------------------------------------------------------

_OPERATING = L(
    novice=(
        "The network built in the first story is running. Six switches hold "
        "exactly the settings the management program worked out, and all "
        "eight cables between them carry data. Each switch also has its own "
        "command line, a place where a person can log in and type settings "
        "directly. Nothing stops them. This story is about what happens to "
        "the description of the network when somebody does."
    ),
    plain=(
        "The fabric from the first build is in service. Every switch holds "
        "the lines derived from the intent and nothing else, and all eight "
        "links carry traffic. Each switch still has its own command line, "
        "which the manager does not guard."
    ),
    standard=(
        "The finished fabric of the default trace: 90 lines on six switches, "
        "all of them sent by the manager, eight links carrying. The declared "
        "fabric and the real one agree. Each switch still has a command line "
        "of its own, and a line typed there does not pass through the intent."
    ),
    technical=(
        "Steady state of simulate(): pushed == derived on 6/6, typed 0, 8/8 "
        "sessions, intent revision 1. CLI access to the switches is "
        "independent of the manager."
    ),
    expert="Steady state. 90 lines, 0 typed, revision 1.",
)

_FLAP = L(
    novice=(
        "Late at night one socket on leaf 2, the one cabled to spine 1, "
        "starts switching on and off again and again. People call that "
        "flapping. Each time it drops, the switches have to work out their "
        "routes again, and the servers in rack 2 see short interruptions. "
        "The management program's description of the network is unchanged, "
        "because the description says which cables should exist, not "
        "whether they are behaving."
    ),
    plain=(
        "Leaf 2's uplink to spine 1 starts flapping: the port goes down and "
        "comes back, over and over. Routing sessions on it keep resetting. "
        "The intent has nothing to say about a failing optic or cable."
    ),
    standard=(
        "Port Eth1/1 on leaf 2, its uplink to spine 1, starts to flap. Each "
        "bounce resets the routing session on that link. The configuration "
        "is correct; the fault is physical, so no value in the intent is "
        "wrong and nothing to derive would change it. The flap is "
        "illustrative."
    ),
    technical=(
        "l2-s1 flapping (leaf-2 Eth1/1), eBGP session cycling. Physical "
        "fault: running config == intent, drift 0. Illustrative event."
    ),
    expert="l2-s1 flaps. Config is right; the hardware is not.",
)

_TYPED = L(
    novice=(
        "The engineer on duty logs in to leaf 2 directly and types one line "
        "that turns the bad socket off. The flapping stops at once, because "
        "a socket that is off cannot switch on and off. Rack 2 now has one "
        "path out instead of two. The fix is sensible, and it is written "
        "down in one place only: on that switch. The management program has "
        "not been told. Its own record still says leaf 2 matches the plan, "
        "because it has not looked since it sent the settings."
    ),
    plain=(
        "The engineer logs in to leaf 2 and shuts the port down. The "
        "flapping stops and rack 2 is left on one uplink. The line exists "
        "only on the switch. The manager's last reading still shows no "
        "difference, because it has not read the switch since."
    ),
    standard=(
        "The on-call engineer types one line on leaf 2 that shuts Eth1/1. "
        "The flapping stops; leaf 2 is down to one uplink, one spine failure "
        "from isolation. Now linesDrifted is 1 and linesDriftKnown is 0: the "
        "switch differs from the intent and the manager's record does not "
        "show it, because nobody has asked it to look."
    ),
    technical=(
        "CLI on leaf-2: shutdown on Eth1/1 (pseudo-config line). typed 1, "
        "switchesConfiguredByHand 1, linesDrifted 1, linesDriftKnown 0. "
        "leaf-2 single-homed to spine-2."
    ),
    expert="shutdown typed on leaf-2. Drifted 1, known 0, leaf single-homed.",
)

_READ = L(
    novice=(
        "Next morning somebody asks the management program to check leaf 2. "
        "It saves a copy of the switch's current settings over the "
        "management network and compares it with the copy saved earlier. "
        "One line is new: the one that turns the socket off. Only now does "
        "the program's count of changed lines rise to one. Dell's manual "
        "describes this comparison as something a person asks for. This twin "
        "found nothing saying the program goes looking by itself."
    ),
    plain=(
        "The next morning an operator has the manager back up leaf 2 and "
        "compare that backup with the earlier one. The typed line shows up "
        "and linesDriftKnown becomes 1. Dell documents this comparison as "
        "an action a person takes, not an automatic check."
    ),
    standard=(
        "An operator takes a backup of leaf 2 and views the drift between it "
        "and the earlier one, which Dell's 2.2.1 guide describes as choosing "
        "two local backups and viewing the difference. One added line: "
        "linesDriftKnown rises to 1, a night after the switch changed. The "
        "comparison reports; it changes nothing. The guide page describes no "
        "automatic check, so without this request the manager would not "
        "know."
    ),
    technical=(
        "On-demand backup of leaf-2, View Config Drift against the prior "
        "local backup: +1 line. linesDriftKnown 1 = linesDrifted. Read-only; "
        "no scheduled drift check found in the 2.2.1 guide page."
    ),
    expert="Backup diff on request: +1 line. Known catches up with truth.",
)

_DECIDE = {
    "overwrite": L(
        novice=(
            "Under this rule nothing is done with the line. Dell's manual "
            "says that settings the management program looks after, if "
            "changed by hand on a switch, are replaced by the program's own "
            "version without any warning. Turning a socket off is on that "
            "list. So the line stays for now, with no owner and no written "
            "reason, until the program next writes to the switch."
        ),
        plain=(
            "Nothing is decided about the line. Dell's guide says the "
            "manager's configuration takes precedence over command-line "
            "changes to settings it manages, without warning, and shutdown "
            "is one of them. The line survives only until the next push."
        ),
        standard=(
            "No decision is recorded. Dell's guide says that for the "
            "commands SFM manages, shutdown among them, its configuration "
            "takes precedence and overrides switch-side changes without "
            "warnings. The line has no owner, no reason and no place in the "
            "intent: it lasts until the manager next writes leaf 2."
        ),
        technical=(
            "No action. shutdown is in the SFM-managed CLI command list "
            "(user guide 1.0.0 / 1.4.1): SFM config takes precedence, "
            "silently. Line pending removal at next push."
        ),
        expert="Left as typed. SFM-managed command: the next write wins.",
    ),
    "adopt": L(
        novice=(
            "Under this rule the typed line is taken into the description of "
            "the network, with a name beside it and a reason: the on-call "
            "engineer turned the socket off and wants it left off until the "
            "cable is checked. The program now treats the line as something "
            "it should produce itself, so it no longer counts as a "
            "difference. This rule is an idea this twin is testing. This twin "
            "found no Dell description of it."
        ),
        plain=(
            "The line is added to the intent for leaf 2 with an owner and a "
            "reason. From now on the manager derives it along with the rest, "
            "so it stops counting as drift. Adopting is a design choice "
            "here, not a documented Dell feature."
        ),
        standard=(
            "The line joins the intent as an exception on leaf 2, owned by "
            "the on-call engineer, with the reason written beside it. That "
            "makes a new revision: the next derivation produces the line, so "
            "drift falls to 0 with the port still shut. This is a design "
            "choice of this twin; no Dell description of adopting a typed "
            "line was found."
        ),
        technical=(
            "Intent revision 2: per-switch exception on leaf-2 {line, owner, "
            "reason}. derive(leaf-2) now yields it; drifted 0, known 0. "
            "Design choice, not sourced."
        ),
        expert="Adopted as a leaf-2 exception with owner and reason (design choice).",
    ),
    "flag": L(
        novice=(
            "Under this rule the program marks leaf 2 as held: it will not "
            "write anything to that switch until a person has looked at the "
            "difference. The line stays on the switch, and the program keeps "
            "reminding everyone that leaf 2 differs. The other five switches "
            "carry on as normal. This rule is an idea this twin is testing. "
            "This twin found no Dell description of it."
        ),
        plain=(
            "Leaf 2 is flagged and held: no push goes to it until someone "
            "resolves the difference. The other switches are not affected. "
            "Holding a switch is a design choice here, not a documented Dell "
            "feature."
        ),
        standard=(
            "Leaf 2 is flagged and its pushes are held until a person "
            "settles the difference. The line stays, still counted as drift, "
            "and the other five switches remain open to changes. This is a "
            "design choice of this twin; no Dell description of holding a "
            "drifted switch was found."
        ),
        technical=(
            "leaf-2 push_held = true; drift stays 1 (known 1). Other 5 "
            "unaffected. Design choice, not sourced."
        ),
        expert="leaf-2 held; drift stays on the books (design choice).",
    ),
}

_CHANGE = L(
    novice=(
        "A few days later there is an ordinary change. The company moves its "
        "clock server to a new address, so the operator changes that one "
        "value in the description of the network. Every switch gets one new "
        "line in place of an old one. Nothing about the change mentions "
        "leaf 2's socket. The program has not sent anything yet."
    ),
    plain=(
        "Days later the time server moves. The operator changes that one "
        "value in the intent and the manager derives all six switches "
        "again. It has nothing to do with the port on leaf 2. Nothing is "
        "pushed yet."
    ),
    standard=(
        "A routine change to the intent: the NTP server moves from 10.0.0.10 "
        "to 10.0.0.12. All six switches are derived again, one line each. "
        "The change has nothing to do with leaf 2's port, which is why the "
        "push that follows is where a forgotten fix gets caught out."
    ),
    technical=(
        "Intent edit: ntp 10.0.0.10 -> 10.0.0.12. Re-derive 6 switches, one "
        "line replaced each. New revision, nothing pushed."
    ),
    expert="NTP changed in the intent; re-derived, not yet pushed.",
)

_PUSH = {
    "overwrite": L(
        novice=(
            "The program writes each switch's settings. Leaf 2 receives the "
            "program's version, which knows nothing about the socket being "
            "turned off, so the typed line is gone and the socket comes back "
            "on. No message says so. The program's last check, taken before "
            "this, still shows one changed line, although the switch no "
            "longer has it."
        ),
        plain=(
            "The manager pushes all six switches. On leaf 2 the typed line "
            "is removed and the port comes back up, with no warning. The "
            "manager's last reading still shows one drifted line, which is "
            "now out of date."
        ),
        standard=(
            "The push re-sends every switch its whole derived configuration. "
            "On leaf 2 that removes exactly the typed line, so Eth1/1 is "
            "enabled again. linesDrifted is 0; linesDriftKnown still says 1 "
            "from the morning's reading. Dell says the override comes "
            "without warnings; that it happens at this push is this twin's "
            "assumption."
        ),
        technical=(
            "Full re-send to 6/6. leaf-2: typed shutdown removed, Eth1/1 up. "
            "drifted 0, known 1 (stale). Silent, per the guide; timing at "
            "push assumed."
        ),
        expert="Pushed 6/6; typed line gone, port back up. Reading now stale.",
    ),
    "adopt": L(
        novice=(
            "The program writes each switch's settings. Leaf 2 gets the new "
            "clock address, and it also gets the line that keeps the socket "
            "off, because that line is now part of the description. Nothing "
            "typed by hand is left anywhere. The socket stays off and rack 2 "
            "stays on one path."
        ),
        plain=(
            "The push carries the new time server to all six switches and "
            "the adopted line to leaf 2. The port stays down. No switch "
            "holds a line the manager did not send."
        ),
        standard=(
            "The push sends six switches the new time server, and leaf 2 its "
            "adopted line with it. The manager now reproduces the fix, so "
            "Eth1/1 stays shut, typed lines return to 0 and one revision of "
            "the intent is live everywhere."
        ),
        technical=(
            "Push 6/6 at one revision; leaf-2 derived set includes the "
            "shutdown. typed 0, drifted 0, port shut."
        ),
        expert="Pushed 6/6 including the exception. Port stays shut.",
    ),
    "flag": L(
        novice=(
            "The program writes the new clock address to five switches and "
            "skips leaf 2, which is on hold. The port stays off, as the "
            "engineer left it. The cost is that the network is now running "
            "two versions of its own description at once: five switches use "
            "the new clock server and leaf 2 still uses the old one."
        ),
        plain=(
            "Five switches receive the change; leaf 2 is skipped. The fix "
            "survives, and two revisions of the intent are now live, with "
            "leaf 2 on the old time server."
        ),
        standard=(
            "The push goes to five switches and leaf 2 is listed as held. "
            "Its typed line survives, and so does its old time server: two "
            "revisions of the intent are now live in one fabric, and they "
            "stay that way until somebody resolves the flag."
        ),
        technical=(
            "Push 5/6; leaf-2 held at revision 1 (old NTP). "
            "intentRevisionsLive 2, drifted 1."
        ),
        expert="5/6 pushed, leaf-2 held. Two revisions live.",
    ),
}

_AFTER = {
    "overwrite": L(
        novice=(
            "The bad socket is on again, so it starts switching on and off "
            "again, exactly as it did that night. A fresh check by the "
            "program finds nothing different, which is true: the switch "
            "matches the description. Nothing anywhere records that a person "
            "once turned the socket off, or why. The engineer may be the "
            "last to find out."
        ),
        plain=(
            "The port flaps again. A new drift reading shows nothing, "
            "because the switch now matches the intent exactly. The reason "
            "for the night's fix is recorded nowhere."
        ),
        standard=(
            "Eth1/1 is enabled, so the fault returns: it flaps again. A "
            "fresh reading shows 0 drifted lines and it is right, the switch "
            "matches the intent. The night's fix lasted until the next "
            "unrelated change, and nothing on record says why it was ever "
            "made."
        ),
        technical=(
            "l2-s1 flapping again. Re-read: drift 0/0. Switch == intent; no "
            "trace of the workaround or its cause."
        ),
        expert="Flap returns; drift reads 0. The fix left no record.",
    ),
    "adopt": L(
        novice=(
            "The network is calm and a fresh check finds nothing different. "
            "Rack 2 still has only one path, so one spine switch failing "
            "would cut it off. Nothing will complain, because the "
            "description now says the socket should be off. The name and "
            "reason written beside the line are what let someone come back "
            "and remove it."
        ),
        plain=(
            "No flapping and no drift, but leaf 2 is still on one uplink. "
            "The intent now asks for that, so no check will report it. The "
            "owner and reason are what bring someone back to remove the "
            "exception."
        ),
        standard=(
            "A fresh reading shows 0 drift and the port stays quiet. Leaf 2 "
            "is still one spine failure from isolation, and the drift check "
            "cannot say so, since the intent now asks for the port to be "
            "shut. The owner and the reason are the only things that turn a "
            "permanent exception back into a repair job."
        ),
        technical=(
            "Re-read: drift 0. leaf-2 single-homed by intent; invisible to "
            "drift comparison. Exception carries owner and reason."
        ),
        expert="Clean reading, leaf-2 still single-homed. The exception must be retired by hand.",
    ),
    "flag": L(
        novice=(
            "A fresh check still shows one changed line on leaf 2, so the "
            "problem stays visible. The port is still off, rack 2 has one "
            "path, and leaf 2 is falling behind: every later change will "
            "miss it too. Somebody has to decide whether to keep the line or "
            "remove it, and until then the network is partly one version and "
            "partly another."
        ),
        plain=(
            "The drift is still reported and leaf 2 is still held. Each "
            "further change to the intent will skip it, so the gap grows "
            "until someone decides to keep the line or drop it."
        ),
        standard=(
            "A fresh reading still shows 1 drifted line. The flag keeps the "
            "question open: the port is shut, leaf 2 is one spine failure "
            "from isolation, and every later change will pass it by until a "
            "person adopts the line or removes it."
        ),
        technical=(
            "Re-read: drift 1. leaf-2 held, single-homed, one revision "
            "behind; lag accrues with each intent change."
        ),
        expert="Flag open: 1 drifted line, leaf-2 a revision behind.",
    ),
}

_LABELS = {
    "operating": ("The fabric is in service", None),
    "flap": ("A leaf uplink starts flapping", None),
    "typed": ("An engineer disables the port from the switch itself", None),
    "read": ("The manager is asked, and sees one changed line", None),
    "decide": {
        "overwrite": "Nothing is recorded about the line",
        "adopt": "The line is adopted into the intent",
        "flag": "Leaf 2 is flagged and held",
    },
    "change": ("A later change: the time server moves", None),
    "push": {
        "overwrite": "The push removes the typed line",
        "adopt": "The push reproduces the adopted line",
        "flag": "Five switches are pushed; leaf 2 is held",
    },
    "after": {
        "overwrite": "The port flaps again",
        "adopt": "Quiet, on one uplink",
        "flag": "The flag stays open",
    },
}


def _label(phase: str, policy: str) -> str:
    entry = _LABELS[phase]
    return entry[policy] if isinstance(entry, dict) else entry[0]


# --- the trace -----------------------------------------------------------------


def simulate_drift(policy: str = "overwrite") -> list[DriftState]:
    """The trace for one policy. Unknown policies raise ``KeyError``."""
    if policy not in POLICIES:
        raise KeyError(policy)

    # What the intent on record says; what is on each switch; what the manager
    # has sent; and what its last reading of each switch showed.
    intent = {sw: derive_config(sw) for sw in SWITCHES}
    sent = {sw: list(intent[sw]) for sw in SWITCHES}
    running = {sw: list(intent[sw]) for sw in SWITCHES}
    reading = {sw: list(intent[sw]) for sw in SWITCHES}
    # The record the manager compares a reading with: what it sent, plus
    # anything adopted since.
    record = {sw: list(intent[sw]) for sw in SWITCHES}
    revision = {sw: 1 for sw in SWITCHES}
    known: dict[str, set[str]] = {sw: set() for sw in SWITCHES}
    exceptions: dict[str, list[str]] = {sw: [] for sw in SWITCHES}
    removed: list[tuple[str, str]] = []
    held: set[str] = set()
    head = 1
    port = "up"
    fabric = new_fabric(miscabled=False)
    read_cabling(fabric)
    states: list[DriftState] = []

    def difference(sw: str, lines: list[str]) -> set[str]:
        return set(lines) ^ set(record[sw])

    def read() -> None:
        for sw in SWITCHES:
            reading[sw] = list(running[sw])
            known[sw] = difference(sw, reading[sw])

    def diff_rows() -> list[DriftLine]:
        rows: list[DriftLine] = []
        for sw in SWITCHES:
            every = dict.fromkeys([*intent[sw], *running[sw], *reading[sw]])
            for line in every:
                here = (line in intent[sw], line in running[sw], line in reading[sw])
                adopted = line in exceptions[sw]
                if all(here) and not adopted:
                    continue
                if adopted:
                    origin = "adopted"
                elif line not in sent[sw] and line in running[sw]:
                    origin = "typed"
                elif sw in held:
                    origin = "held"
                elif (line in intent[sw]) != (line in running[sw]):
                    origin = "waiting"
                elif (sw, line) in removed:
                    origin = "removed"
                else:
                    continue  # only the reading is out of date on a replaced line
                rows.append(DriftLine(
                    switch=sw, line=line, in_intent=here[0], on_switch=here[1],
                    in_last_reading=here[2], origin=origin,
                    owner=ADOPT_OWNER if adopted else None,
                    reason=ADOPT_REASON if adopted else None,
                ))
        return rows

    def snapshot(phase: str, description: str, when: str, active: list[str],
                 cost: int = 2) -> None:
        links = []
        for l in fabric["links"]:
            mine = l["id"] == PORT_LINK
            links.append(LinkState(
                id=l["id"], leaf=l["leaf"], leaf_port=l["leaf_port"],
                blueprint_spine=l["bp_spine"], blueprint_port=l["bp_port"],
                cabled_spine=l["cabled_spine"], cabled_port=l["cabled_port"],
                observed_spine=l["obs_spine"], observed_port=l["obs_port"],
                status=link_status(l), configured=True,
                carrying=not (mine and port == "shut"),
            ))
        switches = []
        for sw in SWITCHES:
            typed = [x for x in running[sw] if x not in sent[sw]]
            switches.append(DriftSwitchState(
                id=sw, name=hostname(sw), role="spine" if sw in SPINES else "leaf",
                lines_intent=len(intent[sw]), lines_on_switch=len(running[sw]),
                lines_pushed=len(running[sw]) - len(typed), lines_typed=len(typed),
                intent_revision=revision[sw], push_held=sw in held,
            ))
        uplinks: dict[str, int] = {leaf: 0 for leaf in LEAVES}
        for link in links:
            if link.carrying:
                uplinks[link.leaf] += 1
        states.append(DriftState(
            step=len(states), phase=phase, label=_label(phase, policy),
            description=description, when=when, active_regions=active,
            switches=switches, links=links, lines=diff_rows(),
            port_link=PORT_LINK, port_state=port,
            lines_drifted=sum(len(difference(sw, running[sw])) for sw in SWITCHES),
            lines_drift_known=sum(len(known[sw]) for sw in SWITCHES),
            switches_configured_by_hand=sum(1 for s in switches if s.lines_typed),
            intent_revision=head,
            intent_revisions_live=len(set(revision.values())),
            held_switches=sorted(held),
            links_carrying_traffic=sum(1 for l in links if l.carrying),
            leaves_one_failure_from_isolation=sum(
                1 for n in uplinks.values() if n < len(SPINES)),
            cycle_cost=cost,
        ))

    spine_of_port = next(l.spine for l in ANATOMY.links if l.id == PORT_LINK)
    all_switches = list(SWITCHES)

    snapshot("operating", _OPERATING, "Day 1, afternoon", ["monitor", OOB, *all_switches])

    port = "flapping"
    snapshot("flap", _FLAP, "Day 1, night", [LEAF, spine_of_port], cost=3)

    running[LEAF].append(TYPED_LINE)
    port = "shut"
    snapshot("typed", _TYPED, "Day 1, night", [LEAF], cost=4)

    read()
    snapshot("read", _READ, "Day 2, morning", ["monitor", OOB, LEAF], cost=4)

    if policy == "adopt":
        head += 1
        exceptions[LEAF].append(TYPED_LINE)
        intent[LEAF] = [*derive_config(LEAF), *exceptions[LEAF]]
        record[LEAF].append(TYPED_LINE)
        known[LEAF] = difference(LEAF, reading[LEAF])
        decide_active = ["intent", "derive"]
    elif policy == "flag":
        held.add(LEAF)
        decide_active = ["monitor", LEAF]
    else:
        decide_active = [LEAF]
    snapshot("decide", _DECIDE[policy], "Day 2, morning", decide_active)

    head += 1
    for sw in SWITCHES:
        intent[sw] = [*derive_config(sw, ntp=NEW_NTP), *exceptions[sw]]
    snapshot("change", _CHANGE, "Day 6", ["intent", "derive"])

    pushed = [sw for sw in SWITCHES if sw not in held]
    for sw in pushed:
        removed.extend((sw, x) for x in running[sw]
                       if x not in sent[sw] and x not in intent[sw])
        running[sw] = list(intent[sw])
        sent[sw] = list(intent[sw])
        record[sw] = list(intent[sw])
        revision[sw] = head
    if TYPED_LINE not in running[LEAF]:
        port = "up"
    snapshot("push", _PUSH[policy], "Day 6", ["deploy", OOB, *pushed], cost=len(pushed))

    read()
    if port == "up":
        port = "flapping"  # nobody repaired the optic or the cable
    after_active = {
        "overwrite": [LEAF, spine_of_port],
        "adopt": ["monitor", OOB, LEAF],
        "flag": ["monitor", OOB, LEAF],
    }[policy]
    snapshot("after", _AFTER[policy], "Day 6, later", after_active, cost=3)
    return states


# --- the listing ----------------------------------------------------------------

SOURCES = [
    SourceLink(
        label="Dell: SFM user guide 1.4.1, SONiC CLI commands managed by SFM",
        url="https://www.dell.com/support/manuals/en-us/smartfabric-manager-for-sonic/sfm-141-user-guide-pub/sonic-cli-commands-managed-by-sfm?guid=guid-e7792c9b-33a0-4609-82e6-cecd473cbbed&lang=en-us",
    ),
    SourceLink(
        label="Dell: SFM user guide 2.2.1, View switch configuration drift",
        url="https://www.dell.com/support/manuals/en-us/smartfabric-manager-for-sonic/sfm-221-user-guide-pub/view-switch-configuration-drift?guid=guid-294dd6f4-d6ac-4b4b-822b-dbce5ec691a7&lang=en-us",
    ),
]

SCENARIOS: list[ScenarioInfo] = [
    ScenarioInfo(
        id=HEALTHY,
        name="The first build",
        summary=L(
            novice="From bare switches to a working network, with the cabling checked first.",
            standard="One intent, from racked switches to a fabric in service.",
            expert="Declare, derive, validate, push.",
        ),
    ),
    ScenarioInfo(
        id=HAND_FIX,
        name="A fix typed at night",
        summary=L(
            novice=(
                "Weeks later, someone turns a socket off by typing on the switch "
                "itself. See whether that survives the next change."
            ),
            standard=(
                "An engineer shuts a flapping port from the switch. A later, "
                "unrelated change decides what happens to that line."
            ),
            expert="CLI shutdown vs. the next intent push.",
        ),
        note=L(
            novice=(
                "Dell's manual says the program's settings win over typed ones, "
                "without a warning, and lets a person compare two saved copies of a "
                "switch's settings. The other two rules, keeping the line or holding "
                "the switch, are ideas this twin tries out. The port, the times and "
                "the lines are made up for the lesson."
            ),
            standard=(
                "Sourced: SFM's configuration overrides switch-side changes to the "
                "commands it manages (guides 1.0.0 and 1.4.1), and drift is viewed by "
                "comparing two local backups (2.2.1). Adopt and flag are design "
                "choices. The port, the flap, the times, the lines and the "
                "override's happening at the next push are illustrative."
            ),
            expert=(
                "Override and backup diff: Dell. Adopt, flag, push timing: this "
                "twin. Values illustrative."
            ),
        ),
        policies=[
            PolicyInfo(id="overwrite", name="Overwrite", basis="dell", summary=L(
                novice="The program's version wins and the typed line is removed. Dell documents this.",
                standard="The next push replaces the typed line, without warning (Dell's guide).",
                expert="SFM config wins.",
            )),
            PolicyInfo(id="adopt", name="Adopt", basis="design", summary=L(
                novice="The typed line is added to the plan, with a name and a reason. This twin's idea.",
                standard="The line joins the intent with an owner and a reason (design choice).",
                expert="Per-switch exception.",
            )),
            PolicyInfo(id="flag", name="Flag and hold", basis="design", summary=L(
                novice="Nothing is written to that switch until a person decides. This twin's idea.",
                standard="Pushes to that switch are held; the others proceed (design choice).",
                expert="Hold leaf-2.",
            )),
        ],
        sources=SOURCES,
    ),
]


def drift_response(policy: str) -> DriftResponse:
    return DriftResponse(scenario=HAND_FIX, policy=policy, trace=simulate_drift(policy))


__all__ = [
    "ADOPT_OWNER", "ADOPT_REASON", "HAND_FIX", "HEALTHY", "LEAF", "NEW_NTP", "NTP",
    "POLICIES", "PORT_LINK", "SCENARIOS", "TYPED_LINE", "drift_response",
    "simulate_drift",
]
