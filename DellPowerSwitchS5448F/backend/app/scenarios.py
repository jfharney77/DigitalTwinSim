"""The pair's two failure traces (TI-060): the interconnect fails.

Pure, like ``engine.py``: every counter comes from the engine's ``_counters``
and from the small functions below, which take the state of the two links
between the leaves. ``vlti-down`` fails the interconnect and leaves the
heartbeat running; ``split-brain`` fails both, as when both are cabled
through one path. Scope is SmartFabric OS10. SONiC MC-LAG may behave
differently and is not modelled. Orphan ports and role preemption are not
modelled either.

How the behaviour was read: the OS10 user guide pages through search excerpts
only; the both-links-down case from a 2015 blog quoting an older Dell VLT
reference guide. See ``BASIS`` below. Every elapsed time is illustrative
apart from the 30 s heartbeat interval and the 90 s delay-restore.
"""

from __future__ import annotations

from .engine import (
    BONDS,
    DELAY_RESTORE_SECONDS,
    HEARTBEAT_SECONDS,
    LEAF_A,
    LEAF_B,
    LEAVES,
    SERVERS_DRAWN,
    SPINES,
    _counters,
)
from .leveling import L
from .models import BuildChoice, FailureState, ScenarioInfo, SourceLink

UPGRADE_ID = "upgrade"
VLTI_DOWN_ID = "vlti-down"
SPLIT_BRAIN_ID = "split-brain"


# --- the rules -----------------------------------------------------------------


def secondary_holds_ports(vlti_up: bool, heartbeat_up: bool) -> bool:
    """OS10: interconnect gone but the primary still answers the heartbeat, so
    the secondary shuts its server-facing ports."""
    return not vlti_up and heartbeat_up


def leaves_claiming_primary(vlti_up: bool, heartbeat_up: bool) -> int:
    """Once the leaves have reacted: with neither path, each concludes its
    peer is dead and acts as primary."""
    return len(LEAVES) if not vlti_up and not heartbeat_up else 1


def pair_consistent(vlti_up: bool, forwarding: tuple[str, ...]) -> bool:
    """Two forwarding leaves stay in step only over the interconnect. One
    leaf alone has nothing to disagree with."""
    return vlti_up or len(forwarding) < 2


# --- building a step -----------------------------------------------------------

_SERVER_SIDE = ["logical-switch", *BONDS, *SERVERS_DRAWN]
_BOTH = [*SPINES, "uplinks", LEAF_A, LEAF_B, *_SERVER_SIDE]
_A_ONLY = [*SPINES, "uplinks", LEAF_A, *_SERVER_SIDE]

_T_HEALTHY = 3_600
_T_FAULT = _T_HEALTHY + 1
_T_REACT = _T_FAULT + HEARTBEAT_SECONDS
_T_REPAIR = _T_FAULT + 600  # illustrative: ten minutes to fix the path
_T_RESTORED = _T_REPAIR + DELAY_RESTORE_SECONDS


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    *,
    at: int,
    active: list[str],
    forwarding: tuple[str, ...] = LEAVES,
    vlti: bool = True,
    heartbeat: bool = True,
    claiming: int = 1,
    cost: int = 2,
) -> FailureState:
    return FailureState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        elapsed_seconds=at,
        cycle_cost=cost,
        vlti_up=vlti,
        heartbeat_up=heartbeat,
        pair_consistent=pair_consistent(vlti, forwarding),
        leaves_claiming_primary=claiming,
        **_counters(up=LEAVES, forwarding=forwarding, formed=True, versions=1,
                    primary=LEAF_A, pair=True),
    )


def _healthy(step: int = 0) -> FailureState:
    return _state(
        step, "traffic", "A healthy pair, both leaves forwarding",
        L(
            standard=(
                "Where the upgrade trace was before anything happened: a VLT "
                "domain formed, leaf A primary, leaf B secondary, every "
                "server's bond up with a member on each leaf. Two separate "
                "things join the leaves. The interconnect (VLTi) keeps their "
                "MAC and ARP tables the same. The heartbeat, over another "
                "path, only says whether the other leaf is still there."
            ),
            novice=(
                "The rack is working normally. Two switches act as one, and "
                "every server has one cable to each. The switches are joined "
                "to each other in two ways. Thick direct cables, the "
                "interconnect, let them copy their records to each other. A "
                "small check-in message, the heartbeat, travels another way "
                "and only says: I am still here."
            ),
            plain=(
                "A working pair: both switches carry traffic and every bond "
                "has two cables up. The interconnect keeps the switches' "
                "tables matched. The heartbeat, on a different path, lets "
                "each switch check the other is alive."
            ),
            technical=(
                "Steady VLT domain: A primary, B secondary, 48 LAGs at two "
                "members. VLTi carries MAC/ARP sync; the backup destination "
                "carries a 30 s heartbeat for liveness only."
            ),
            expert="Healthy VLT: VLTi syncing, OOB heartbeat up, both peers forwarding.",
        ),
        at=_T_HEALTHY,
        active=[*_BOTH, "vlti", "heartbeat"],
    )


def _steady(step: int, at: int) -> FailureState:
    return _state(
        step, "steady", "Back to the pair the trace started with",
        L(
            standard=(
                "Interconnect up, heartbeat up, one primary, both leaves "
                "forwarding, every bond on two members: the same counters as "
                "before the fault. Repair order mattered. The interconnect "
                "came back first, because tables can only be matched over "
                "it, and the server ports came back after they were."
            ),
            novice=(
                "Everything is as it was at the start: both cables between "
                "and around the switches work, one switch is in charge, and "
                "every server has two working cables. The direct link was "
                "fixed first, so the switches could compare records before "
                "taking server traffic again."
            ),
            plain=(
                "The pair is whole again, with the same numbers as before "
                "the fault. The interconnect was restored first so the "
                "tables could be matched before ports reopened."
            ),
            technical=(
                "Steady state restored: VLTi and backup link up, single "
                "primary, 48 LAGs at two members, 100%. Recovery ordered "
                "VLTi, table sync, delay-restore, VLT ports."
            ),
            expert="Recovered: VLTi first, then delay-restore, then VLT ports. Counters as at start.",
        ),
        at=at,
        active=[*_BOTH, "vlti", "heartbeat"],
        cost=1,
    )


def simulate_vlti_down() -> list[FailureState]:
    """The interconnect fails; the heartbeat still works."""
    held = (LEAF_A,) if secondary_holds_ports(False, True) else LEAVES
    return [
        _healthy(),
        _state(
            1, "fault", "The interconnect fails; both leaves are still alive",
            L(
                standard=(
                    "The VLTi goes down. Neither leaf has failed: both are "
                    "powered, both still forward, and both still have their "
                    "uplinks. What is gone is the only path for keeping their "
                    "MAC and ARP tables the same, so from this instant the two "
                    "can drift apart. From where leaf B sits, a dead "
                    "interconnect and a dead leaf A look alike."
                ),
                novice=(
                    "The direct cables between the two switches stop working. "
                    "Both switches are fine. But they can no longer copy their "
                    "records to each other. And each one, looking only at "
                    "those cables, cannot tell whether the other switch has "
                    "died or only the cables have."
                ),
                plain=(
                    "The interconnect fails. Both switches are still running "
                    "and passing traffic, but they can no longer keep their "
                    "tables matched, and the silence alone does not say "
                    "whether the other switch is dead."
                ),
                technical=(
                    "VLTi down, both peers up and forwarding. MAC/ARP sync "
                    "lost. Peer death and VLTi failure are indistinguishable "
                    "on the VLTi itself."
                ),
                expert="VLTi down, peers alive, sync lost, cause not yet known.",
            ),
            at=_T_FAULT,
            active=[*_BOTH, "heartbeat"],
            vlti=False,
        ),
        _state(
            2, "detect", "The heartbeat answers: leaf A is alive",
            L(
                standard=(
                    "Leaf B asks over the other path. The heartbeat still "
                    "reaches leaf A, so the answer is that the primary is up "
                    "and only the interconnect has failed. This is the one "
                    "question the heartbeat exists to answer. It carries no "
                    "traffic and no table entries, so it cannot replace the "
                    "interconnect. It can say which leaf should step back."
                ),
                novice=(
                    "Leaf B checks the other way, using the small check-in "
                    "message. Leaf A answers. So leaf A is alive, and only "
                    "the direct cables are broken. That is all the check-in "
                    "message is for. It cannot do the direct cables' job, but "
                    "it tells the switches which one should step aside."
                ),
                plain=(
                    "The heartbeat still gets through, so leaf B learns that "
                    "leaf A is alive and only the interconnect is broken. The "
                    "heartbeat cannot carry traffic or tables; it only tells "
                    "the secondary what to do next."
                ),
                technical=(
                    "Backup link reports the primary up: VLTi failure, not "
                    "peer failure. The heartbeat carries liveness only, no "
                    "sync and no data."
                ),
                expert="Heartbeat up: primary alive, so this is VLTi failure.",
            ),
            at=_T_REACT,
            active=[*_BOTH, "heartbeat"],
            vlti=False,
        ),
        _state(
            3, "holddown", "Leaf B shuts its server ports on purpose",
            L(
                standard=(
                    "The secondary shuts its VLT ports, the ones facing the "
                    "servers. Leaf B is healthy and doing nothing for them on "
                    "purpose. Every bond drops to one member on leaf A, so "
                    "bonds down stays 0 and capacity is 50%. Leaf A is still "
                    "the only primary. Half capacity is the good outcome here. "
                    "One leaf alone cannot disagree with anything, while 100% "
                    "from two leaves that cannot compare tables would be the "
                    "broken state."
                ),
                novice=(
                    "Leaf B now turns off its own cables to the servers, even "
                    "though nothing is wrong with them. Every server carries "
                    "on using its other cable, so no server is cut off, but "
                    "the rack runs at half speed. This is the right result. "
                    "Half speed from one switch that knows the truth is safer "
                    "than full speed from two switches that can no longer "
                    "compare notes."
                ),
                plain=(
                    "Leaf B deliberately shuts its server-facing ports. No "
                    "bond goes down and capacity halves. That is better than "
                    "the full capacity you would see if both kept forwarding "
                    "without matched tables, because one switch cannot "
                    "contradict itself."
                ),
                technical=(
                    "Secondary brings down its VLT port channels; LAGs on A "
                    "only, 0 down, 50%, one primary. Preferred over 100% from "
                    "two unsynchronised peers. B's uplinks are not VLT ports "
                    "and are not modelled as down; the uplink figure counts "
                    "what servers reach."
                ),
                expert="Secondary's VLT LAGs down. 50%, one primary. Better than 100% unsynced.",
            ),
            at=_T_REACT + 1,
            active=[*_A_ONLY, LEAF_B, "heartbeat"],
            forwarding=held,
            vlti=False,
            cost=6,
        ),
        _state(
            4, "recover", "The interconnect is repaired; leaf B still waits",
            L(
                standard=(
                    "The VLTi is fixed first. The leaves compare MAC and ARP "
                    "tables over it while leaf B keeps its server ports down "
                    "for the delay-restore timer, 90 seconds by default. "
                    "Nothing has rebooted, but the tables had stopped being "
                    "shared, so leaf B catches up before it takes traffic."
                ),
                novice=(
                    "The direct cables are repaired. Leaf B still keeps its "
                    "server cables off for 90 seconds while it copies the "
                    "latest records from leaf A, so that it does not take in "
                    "data it would not know where to send."
                ),
                plain=(
                    "The interconnect returns. Leaf B waits out the 90-second "
                    "delay-restore timer, matching its tables with leaf A, "
                    "before reopening its server ports."
                ),
                technical=(
                    "VLTi restored; MAC/ARP resync; secondary holds VLT port "
                    "channels for delay-restore (90 s default)."
                ),
                expert="VLTi back. delay-restore 90 s on the secondary.",
            ),
            at=_T_REPAIR,
            active=[*_A_ONLY, LEAF_B, "vlti", "heartbeat"],
            forwarding=(LEAF_A,),
            cost=4,
        ),
        _state(
            5, "restore", "Leaf B's server ports come back",
            L(
                standard=(
                    "Delay-restore expires and leaf B reopens its VLT ports. "
                    "Each server adds the second member back under the same "
                    "shared system MAC. Capacity returns to 100%."
                ),
                novice=(
                    "The wait ends. Leaf B turns its server cables back on, "
                    "and every server has two working cables again."
                ),
                plain=(
                    "The timer ends, leaf B's ports come up and every bond "
                    "has two members again."
                ),
                technical="delay-restore expiry; VLT port channels up, LAGs at two members.",
                expert="Ports up. 2 members, 100%.",
            ),
            at=_T_RESTORED,
            active=[*_BOTH, "vlti", "heartbeat"],
            cost=1,
        ),
        _steady(6, _T_RESTORED + 60),
    ]


def simulate_split_brain() -> list[FailureState]:
    """The interconnect and the heartbeat fail together."""
    claiming = leaves_claiming_primary(False, False)
    return [
        _healthy(),
        _state(
            1, "fault", "One failed path takes the interconnect and the heartbeat",
            L(
                standard=(
                    "Suppose the heartbeat was cabled through the same path as "
                    "the interconnect, and that path fails: both go at once. "
                    "Both leaves are alive and both still forward. Neither has "
                    "any way left to ask whether the other is there."
                ),
                novice=(
                    "This time the check-in message was sent the same way as "
                    "the direct cables, and that way breaks. Both are lost "
                    "together. Both switches are fine, but neither has any "
                    "way left to find out whether the other one is."
                ),
                plain=(
                    "The heartbeat shared the interconnect's path, so one "
                    "failure removes both. Both switches still run and "
                    "neither can check on the other."
                ),
                technical=(
                    "Common-mode failure of VLTi and backup link. Both peers "
                    "up and forwarding; no liveness channel."
                ),
                expert="VLTi and backup link lost together. No liveness channel.",
            ),
            at=_T_FAULT,
            active=_BOTH,
            vlti=False,
            heartbeat=False,
        ),
        _state(
            2, "split", "Each leaf believes the other is dead; both act as primary",
            L(
                standard=(
                    "Silence on both paths reads as a dead peer. Leaf A was "
                    "primary and stays so; leaf B takes the primary role. Both "
                    "keep forwarding and both still answer LACP with the same "
                    "shared system MAC, so no server can tell. Every bond has "
                    "two members, capacity reads 100% and bonds down is 0. "
                    "Those lights are all true and the pair is broken. This is "
                    "worse than the 50% of the other case, where one leaf "
                    "stepped back and only one was making decisions."
                ),
                novice=(
                    "Hearing nothing, each switch decides the other has died. "
                    "Now there are two switches both in charge. The servers "
                    "notice nothing, because both still give the same "
                    "identity: every cable is up and the speed is full. It "
                    "looks better than the other failure, where the rack "
                    "dropped to half speed. It is worse, because nobody is "
                    "keeping the two switches telling the same story."
                ),
                plain=(
                    "Both switches now think they are the only one left, and "
                    "both act as primary. Servers see full capacity and no "
                    "bond down. That 100% is worse than the 50% you get with "
                    "a working heartbeat: two switches are acting as one "
                    "without being able to agree."
                ),
                technical=(
                    "Split brain: both peers primary, both VLT port channels "
                    "up, common vlt-mac, so LAGs stay at two members. 100%, "
                    "0 down, pair inconsistent. Strictly worse than the 50% "
                    "hold-down state."
                ),
                expert="Dual primary. 100%, 0 down, and broken. Worse than the 50% case.",
            ),
            at=_T_REACT,
            active=_BOTH,
            vlti=False,
            heartbeat=False,
            claiming=claiming,
            cost=4,
        ),
        _state(
            3, "drift", "The two tables are no longer one",
            L(
                standard=(
                    "What goes wrong is in the tables. A MAC or ARP entry one "
                    "leaf learns or ages out is no longer copied to the other, "
                    "so the two answers to \"where is this address?\" can "
                    "differ, and each leaf also takes control-plane decisions "
                    "as if it were alone. A frame that needed the interconnect "
                    "to reach its server has no path. How many frames that "
                    "affects depends on the traffic, so the twin gives no "
                    "figure."
                ),
                novice=(
                    "Each switch keeps a list of which computer is on which "
                    "cable. The two lists used to be copies. Now each one "
                    "changes on its own, so the switches can give different "
                    "answers, and data that had to cross between them has no "
                    "way across. How much data that is depends on what the "
                    "servers are doing, so no number is shown."
                ),
                plain=(
                    "The switches stop sharing what they learn. Their address "
                    "tables can now disagree, each makes decisions alone, and "
                    "nothing can cross from one to the other. The twin names "
                    "what becomes wrong and gives no loss figure."
                ),
                technical=(
                    "No MAC/ARP synchronisation: entries diverge as hosts are "
                    "learned and aged independently; both run control "
                    "protocols as primary; no inter-peer forwarding. No loss "
                    "percentage is modelled."
                ),
                expert="Tables diverge, two control planes, no peer path. Loss not quantified.",
            ),
            at=_T_REACT + 300,
            active=_BOTH,
            vlti=False,
            heartbeat=False,
            claiming=claiming,
            cost=6,
        ),
        _state(
            4, "recover", "The interconnect is repaired first; leaf B holds its ports",
            L(
                standard=(
                    "The VLTi is restored before anything else, because it is "
                    "the only thing that can reconcile the two tables. One "
                    "leaf is primary again and leaf B holds its server ports "
                    "down for delay-restore while it synchronises; capacity "
                    "drops to 50% on the way back to health. That leaf B is "
                    "the one that yields is this twin's assumption for this "
                    "case."
                ),
                novice=(
                    "The direct cables are fixed first, because only they can "
                    "bring the two lists back into step. One switch is in "
                    "charge again, and leaf B turns its server cables off for "
                    "90 seconds while it copies the records. The rack dips to "
                    "half speed on its way back to normal."
                ),
                plain=(
                    "Restore the interconnect first. One primary remains and "
                    "leaf B waits out delay-restore while the tables are "
                    "matched, so capacity dips to 50% before it recovers. "
                    "Which leaf yields is assumed here."
                ),
                technical=(
                    "VLTi restored; single primary; secondary holds VLT port "
                    "channels for delay-restore while MAC/ARP resync. Role "
                    "re-resolution to A primary, B secondary is assumed."
                ),
                expert="VLTi first; delay-restore on B; A primary (assumed).",
            ),
            at=_T_REPAIR,
            active=[*_A_ONLY, LEAF_B, "vlti"],
            forwarding=(LEAF_A,),
            heartbeat=False,
            cost=4,
        ),
        _state(
            5, "restore", "The heartbeat moves to its own path; ports come back",
            L(
                standard=(
                    "Delay-restore expires, leaf B's VLT ports come up and the "
                    "heartbeat is restored, this time on a path that cannot "
                    "fail with the interconnect: the out-of-band management "
                    "network, as Dell recommends. That is the design lesson. "
                    "The heartbeat is only worth having where the "
                    "interconnect's failure cannot reach it."
                ),
                novice=(
                    "Leaf B turns its server cables back on. The check-in "
                    "message is restored too, and moved to a separate "
                    "network, so that one broken path can never take both "
                    "again."
                ),
                plain=(
                    "Ports come back and the heartbeat returns, moved to the "
                    "management network so it cannot fail together with the "
                    "interconnect."
                ),
                technical=(
                    "VLT port channels up; backup destination re-established "
                    "over OOB management, path-diverse from the VLTi."
                ),
                expert="Ports up; heartbeat re-homed to OOB management.",
            ),
            at=_T_RESTORED,
            active=[*_BOTH, "vlti", "heartbeat"],
            cost=2,
        ),
        _steady(6, _T_RESTORED + 60),
    ]


SIMULATE = {
    VLTI_DOWN_ID: simulate_vlti_down,
    SPLIT_BRAIN_ID: simulate_split_brain,
}


# --- the build choice ----------------------------------------------------------

#: The step of each failure trace at which the fault has played out.
SETTLED_PHASE = {VLTI_DOWN_ID: "holddown", SPLIT_BRAIN_ID: "split"}

_CHOICES = (
    (
        VLTI_DOWN_ID,
        L(
            standard="Heartbeat on its own path",
            novice="Send the check-in a different way",
            expert="Path-diverse backup link",
        ),
        L(
            standard="The secondary steps back: one primary, half capacity.",
            novice="One switch steps aside: half speed, but one clear boss.",
            expert="Secondary holds down. 50%, one primary.",
        ),
    ),
    (
        SPLIT_BRAIN_ID,
        L(
            standard="Heartbeat shares the interconnect's path",
            novice="Send the check-in the same way as the direct cables",
            expert="Backup link co-routed with VLTi",
        ),
        L(
            standard="Both leaves take primary: full capacity, tables no longer shared.",
            novice="Both switches take charge: full speed, and their records drift apart.",
            expert="Dual primary at 100%, unsynced.",
        ),
    ),
)


def build_choices() -> list[BuildChoice]:
    """The two places the heartbeat can run, each outcome read from its trace."""
    out = []
    for scenario_id, label, outcome in _CHOICES:
        state = next(s for s in SIMULATE[scenario_id]() if s.phase == SETTLED_PHASE[scenario_id])
        out.append(BuildChoice(
            scenario_id=scenario_id,
            label=label,
            outcome=outcome,
            leaves_claiming_primary=state.leaves_claiming_primary,
            capacity_percent=state.capacity_percent,
            bonds_down=state.bonds_down,
            pair_consistent=state.pair_consistent,
        ))
    return out


# --- the list ------------------------------------------------------------------

_GUIDE_LIVELINESS = SourceLink(
    label=(
        "Dell — SmartFabric OS10 User Guide 10.5.0, Configure the VLT peer liveliness check "
        "(secondary shuts its VLT ports when only the VLTi fails; read through search excerpts only)"
    ),
    url="https://www.dell.com/support/manuals/en-us/dell-emc-smartfabric-os10/smartfabric-os-user-guide-10-5-0/configure-the-vlt-peer-liveliness-check?guid=guid-d140525e-19a1-4d53-8334-e7ec196a9da1&lang=en-us",
)
_GUIDE_DELAY = SourceLink(
    label=(
        "Dell — SmartFabric OS10 User Guide 10.5.0, Configure the delay restore timer "
        "(VLT port channel held down on the secondary after a VLTi flap; read through search excerpts only)"
    ),
    url="https://www.dell.com/support/manuals/en-us/dell-emc-smartfabric-os10/smartfabric-os-user-guide-10-5-0/configure-the-delay-restore-timer?guid=guid-c60fa2c6-4ede-44e5-b7a4-a17a1ba17b91&lang=en-us",
)
_ARTICLE = SourceLink(
    label=(
        "Dell InfoHub — SmartFabric OS10 VLT reference architecture article (the backup link tells "
        "a VLTi failure from a peer failure; read through a summary)"
    ),
    url="https://www.dell.com/en-us/infohub/articles/dell-emc-smartfabric-os10-virtual-link-trunking-reference-architecture-guide-1",
)
_BLOG = SourceLink(
    label=(
        "VCDX #200 blog, 2015, quoting an older Dell Networking VLT reference guide (both links "
        "down: both nodes take the primary role and keep forwarding; read through a summary)"
    ),
    url="https://vcdx200.uw.cz/2015/05/dell-force10-vtl-and-vsphere-networking.html",
)

SCENARIOS = [
    ScenarioInfo(
        id=UPGRADE_ID,
        name="Upgrade one leaf",
        summary=L(
            standard=(
                "The pair forms, then the secondary is reloaded for an upgrade. "
                "The peer knows where it went."
            ),
            novice="One switch is restarted on purpose to update its software.",
            expert="Planned secondary reload.",
        ),
        basis=L(
            standard="The sources for this trace are listed under Inside the rack.",
            novice="Where these facts come from is listed on the Inside the rack page.",
            expert="Sources: Inside the rack.",
        ),
    ),
    ScenarioInfo(
        id=VLTI_DOWN_ID,
        name="Interconnect fails, heartbeat alive",
        summary=L(
            standard=(
                "Both leaves are healthy and the link between them is lost. The "
                "secondary learns the primary is up and shuts its server ports."
            ),
            novice=(
                "The direct cables between the switches break. One switch steps "
                "aside so only one is making decisions."
            ),
            expert="VLTi failure with backup link up: secondary holds down.",
        ),
        basis=L(
            standard=(
                "SmartFabric OS10 only; SONiC MC-LAG may differ. The secondary "
                "shutting its ports and the delay-restore on recovery are from "
                "Dell's OS10 guide, read through search excerpts. Timings are "
                "illustrative apart from the 30 s heartbeat and 90 s delay-restore."
            ),
            novice=(
                "This describes Dell's OS10 software. Other software may behave "
                "differently. The key facts were seen only as short search "
                "quotes from Dell's guide, and most times shown are made up."
            ),
            expert="OS10 only. Behaviour from search excerpts; timings illustrative bar 30 s and 90 s.",
        ),
        sources=[_GUIDE_LIVELINESS, _GUIDE_DELAY, _ARTICLE],
    ),
    ScenarioInfo(
        id=SPLIT_BRAIN_ID,
        name="Interconnect and heartbeat both fail",
        summary=L(
            standard=(
                "One failed path removes both. Each leaf believes the other is "
                "dead, and every light stays green."
            ),
            novice=(
                "Both ways the switches talk to each other break at once, and "
                "each thinks it is on its own."
            ),
            expert="Common-mode loss of VLTi and backup link: dual primary.",
        ),
        basis=L(
            standard=(
                "SmartFabric OS10 is the scope, but the both-nodes-primary "
                "behaviour was read from a 2015 blog quoting an older Dell VLT "
                "reference guide, not from a current OS10 document. Which leaf "
                "yields on recovery is this twin's assumption. Orphan ports and "
                "traffic loss are not modelled."
            ),
            novice=(
                "The key fact here comes from an old write-up quoting an older "
                "Dell guide, so treat it with care. Which switch steps back "
                "during the repair is a guess made for this demonstration."
            ),
            expert="Dual-primary from a pre-OS10 guide quoted in 2015; recovery roles assumed.",
        ),
        sources=[_BLOG, _ARTICLE],
    ),
]
