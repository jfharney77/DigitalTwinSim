"""Where a rolling upgrade's hours go (DCI-285).

Pure: inputs in, one :class:`UpgradeResponse` out. No clock, no I/O.

Each host takes a turn, and a turn has five stages:

    evacuate  vMotion copies the host's used memory R to the other hosts.
              Guests rewrite pages while they are copied, so pages are sent
              again: with rho = dirty rate / link rate, the memory sent is
              R / (1 - rho) and the time is that over the link rate.
              At rho >= 1 the copy never converges.
    reboot    firmware and ESXi are updated and the host restarts.
    rejoin    the host is back but its vSAN components are not yet in sync.
    resync    vSAN copies what was written while the host was away.
    checks    health checks, and the host leaves maintenance mode.

**What is read from VMware, and what is not.** Read on 2026-12-19
(``SOURCES``): that pre-copy sends the memory and then, round after round, the
pages dirtied during the round before; the worked example of a 24 GB VM that
sends 24, 8, 3 and 1 GB, which is R / (1 - rho) at rho = 1/3 to the gigabyte;
that when the dirty rate is above the transmit rate the copy cannot converge
and vSphere slows the guest to make it (Stun During Page Send); and that vSAN
waits 60 minutes by default before it rebuilds a host's absent components, so
a shorter absence costs a catch-up copy and a longer one costs a rebuild this
model does not price.

**Every rate and time is an estimate**, and each is an input the response
lists: 70% of memory in use, 80% of the link's line rate usable, 0.5 GB/s
dirtied, 15 minutes to update and reboot, 60 s to rejoin, 50 MB/s of writes
missed, 1 GB/s of resync and 2 minutes of checks.

**The total is a floor.** A real upgrade adds VxRail Manager's own update,
pre-checks across the cluster and firmware that needs a second reboot.

**One difference from the spec this was built from.** Its totals (20.8 minutes
a host, 83.1 for four) leave out the 60 s the host is away before resync
starts, although its resync size counts them. The host is away for those 60 s,
so they are on the clock here: 21.8 minutes a host and 87.1 for four.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    SourceLink,
    UpgradeCluster,
    UpgradeInput,
    UpgradeQuestion,
    UpgradeRequest,
    UpgradeResponse,
    UpgradeRow,
    UpgradeStage,
    UpgradeTurn,
    UpgradeVerdict,
)

# --- inputs, all estimates ------------------------------------------------------

HOSTS = 4
RAM_GB = 512
USED_FRACTION = 0.70
USABLE_LINK_FRACTION = 0.80
LINK_GBPS = 25
DIRTY_GB_S = 0.5
REBOOT_S = 15 * 60
REJOIN_S = 60
WRITE_MB_S = 50.0
RESYNC_GB_S = 1.0
CHECKS_S = 120

# --- read from VMware -------------------------------------------------------------

REPAIR_TIMER_S = 60 * 60  # vSAN's default object repair timer

#: "The vMotion Process Under the Hood": the rounds of a 24 GB VM's pre-copy.
BLOG_ROUNDS_GB = (24, 8, 3, 1)

LINKS: tuple[int, ...] = (10, 25, 100)
RAMS: tuple[int, ...] = (256, 512, 1024, 2048)
DIRTY_RATES: tuple[float, ...] = (0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0)
REBOOTS: tuple[int, ...] = (5, 10, 15, 20, 30, 45, 60, 75)

STAGE_NAMES: tuple[tuple[str, str], ...] = (
    ("evacuate", "Evacuate by vMotion"),
    ("reboot", "Update and reboot"),
    ("rejoin", "Rejoin"),
    ("resync", "vSAN resync"),
    ("checks", "Checks"),
)

UNDER_THE_HOOD = SourceLink(
    label="VMware: The vMotion Process Under the Hood (9 July 2019)",
    url="https://blogs.vmware.com/cloud-foundation/2019/07/09/the-vmotion-process-under-the-hood/",
)
CLOSER_LOOK_EMM = SourceLink(
    label="VMware: A Closer Look at EMM, vSAN maintenance mode and the object repair timer (29 October 2018)",
    url="https://blogs.vmware.com/cloud-foundation/2018/10/29/a-closer-look-at-emm/",
)
SOURCES: list[SourceLink] = [UNDER_THE_HOOD, CLOSER_LOOK_EMM]

INPUTS: list[UpgradeInput] = [
    UpgradeInput(
        id="used-fraction", label="Memory in use on a host", value=USED_FRACTION * 100,
        unit="%", basis="estimate",
        note="With four hosts, the other three run about 93% full while one is out.",
    ),
    UpgradeInput(
        id="usable-link", label="Share of the link's line rate vMotion gets",
        value=USABLE_LINK_FRACTION * 100, unit="%", basis="estimate",
        note="25 GbE then carries 2.5 GB/s.",
    ),
    UpgradeInput(
        id="dirty", label="Memory the guests rewrite while copied", value=DIRTY_GB_S,
        unit="GB/s", basis="estimate",
        note="It varies enormously by workload. It is the slider to move.",
    ),
    UpgradeInput(
        id="reboot", label="Update and reboot a host", value=REBOOT_S / 60, unit="min",
        basis="estimate",
        note="Firmware, ESXi and the server's own power-on with memory training.",
    ),
    UpgradeInput(
        id="rejoin", label="Back on the network before resync starts", value=REJOIN_S,
        unit="s", basis="estimate", note="",
    ),
    UpgradeInput(
        id="writes", label="Writes that miss the absent host", value=WRITE_MB_S, unit="MB/s",
        basis="estimate",
        note="Held constant. Real resync depends on what changed while the host was away.",
    ),
    UpgradeInput(
        id="resync", label="vSAN resync rate", value=RESYNC_GB_S, unit="GB/s",
        basis="estimate", note="",
    ),
    UpgradeInput(
        id="checks", label="Checks and leaving maintenance mode", value=CHECKS_S, unit="s",
        basis="estimate", note="",
    ),
    UpgradeInput(
        id="repair-timer", label="vSAN waits before rebuilding absent components",
        value=REPAIR_TIMER_S / 60, unit="min", basis="read from VMware",
        note="The default. Past it, vSAN starts a rebuild this model does not price.",
    ),
]

# --- prose ------------------------------------------------------------------------

INTRO = L(
    standard=(
        "A rolling upgrade takes the hosts one at a time. Each host moves its "
        "virtual machines away, updates and reboots, and catches up on the "
        "writes it missed. Only the first of those uses the network, and it is "
        "the shorter part."
    ),
    novice=(
        "To upgrade a cluster without switching anything off, VxRail does one "
        "server at a time. First the running virtual machines are moved to the "
        "other servers while they keep working. Then the empty server is "
        "updated and restarted. Then it copies back the data that changed "
        "while it was away. Only the first step depends on how fast the "
        "network is, and it is not the longest step. The restart is."
    ),
    plain=(
        "A cluster is upgraded one server at a time. Each one moves its virtual "
        "machines off, restarts, and catches up. The restart takes most of the "
        "time. A faster network only shortens the move."
    ),
    technical=(
        "Per host: vMotion evacuation, update and reboot, vSAN resync, checks. "
        "Evacuation is the only network-bound stage and the reboot dominates "
        "the turn, so link speed moves the window little."
    ),
    expert=(
        "Per-host turn: evacuate, reboot, resync, checks. Reboot dominates; "
        "only evacuation scales with the vMotion link."
    ),
)

VERDICT_CONVERGES = L(
    standard=(
        "The copy converges. The guests rewrite memory more slowly than the "
        "link carries it, so each round of resent pages is smaller than the "
        "last."
    ),
    novice=(
        "The move finishes. While memory is being copied, the virtual machines "
        "keep changing some of it, and the changed parts must be sent again. "
        "Here the network is faster than the changes, so each resend is "
        "smaller than the one before and the copy catches up."
    ),
    plain=(
        "The move finishes. The network is faster than the virtual machines "
        "change their memory, so the copy catches up."
    ),
    technical=(
        "rho is under 1, so the pre-copy rounds shrink geometrically and the "
        "memory sent is R / (1 - rho)."
    ),
    expert="rho < 1: pre-copy converges, R / (1 - rho) sent.",
)

VERDICT_NEVER = L(
    standard=(
        "The copy never converges. The guests rewrite memory at least as fast "
        "as the link carries it, so the pages left to send never shrink. "
        "vSphere then slows the guests down to finish, and this model gives "
        "no time for that."
    ),
    novice=(
        "The move cannot finish by itself. The virtual machines change their "
        "memory as fast as the network can copy it, so there is always as "
        "much left to send as before. vSphere's answer is to slow the virtual "
        "machines down until the copy catches up. People using them may "
        "notice. This page does not work out how long that takes."
    ),
    plain=(
        "The move cannot finish. Memory changes as fast as the network copies "
        "it. vSphere has to slow the virtual machines down to get it done."
    ),
    technical=(
        "rho is 1 or more: the dirty set does not shrink between rounds. "
        "vSphere applies Stun During Page Send to force convergence; no "
        "duration is modelled."
    ),
    expert="rho >= 1: no convergence without SDPS. Not timed here.",
)

VERDICT_PAST_TIMER = L(
    standard=(
        "The host is away longer than vSAN's 60-minute repair timer. vSAN "
        "starts rebuilding its components on the other hosts before it "
        "returns, and the resync figure here no longer describes what happens."
    ),
    novice=(
        "The server is gone for more than 60 minutes. vSAN waits that long by "
        "default and then assumes the server is not coming back, so it starts "
        "making fresh copies of its data on the other servers. That is much "
        "more copying than the catch-up shown here."
    ),
    plain=(
        "The server is away for more than 60 minutes. After that vSAN starts "
        "rebuilding its data elsewhere, which is far more work than this "
        "page shows."
    ),
    technical=(
        "Absence exceeds the default object repair timer (60 min), so absent "
        "components are rebuilt; the delta-resync estimate does not apply."
    ),
    expert="Away past the 60-minute repair timer: rebuild, not delta resync.",
)

VERDICT_NO_ROOM = L(
    standard=(
        "The other hosts cannot hold this host's virtual machines. Their "
        "memory would be more than full, so the host cannot be emptied."
    ),
    novice=(
        "There is nowhere to put the virtual machines. The other servers do "
        "not have enough free memory between them to take everything this "
        "server is running, so it cannot be emptied and the upgrade cannot "
        "start."
    ),
    plain=(
        "The other servers do not have enough free memory to take this "
        "server's virtual machines. It cannot be emptied."
    ),
    technical="Used memory exceeds the capacity of the remaining hosts; evacuation is refused.",
    expert="No N-1 memory headroom: cannot enter maintenance mode.",
)

VERDICTS: list[UpgradeVerdict] = [
    UpgradeVerdict(id="converges", text=VERDICT_CONVERGES),
    UpgradeVerdict(id="never-converges", text=VERDICT_NEVER),
    UpgradeVerdict(id="past-repair-timer", text=VERDICT_PAST_TIMER),
    UpgradeVerdict(id="memory-does-not-fit", text=VERDICT_NO_ROOM),
]

FLOOR_NOTE = L(
    standard=(
        "This total is a floor. A real upgrade also updates VxRail Manager "
        "itself, runs pre-checks across the cluster, and sometimes needs "
        "firmware that reboots a host twice."
    ),
    novice=(
        "A real upgrade takes longer than this. Before any server is touched, "
        "VxRail Manager updates itself and checks the whole cluster. Some "
        "firmware updates restart a server twice. None of that is counted "
        "here, so read the total as the least it could take."
    ),
    plain=(
        "A real upgrade takes longer. VxRail Manager updates itself first, "
        "checks the cluster, and some updates restart a server twice."
    ),
    technical=(
        "Lower bound: excludes the VxRail Manager update, cluster pre-checks "
        "and double-reboot firmware."
    ),
    expert="A floor: no manager update, pre-checks or double reboots.",
)

PRECOPY_NOTE = L(
    standard=(
        "VMware's own example is a 24 GB virtual machine that sends 24, 8, 3 "
        "and 1 GB in successive rounds, 36 GB in all. That is the formula used "
        "here with a third of the memory rewritten each round."
    ),
    novice=(
        "VMware gives an example. A virtual machine with 24 GB of memory is "
        "copied. While that happens, 8 GB of it changes and is sent again. "
        "While that is sent, 3 GB changes, then 1 GB. In all 36 GB crosses "
        "the network to move 24 GB. The sum on this page gives the same "
        "answer."
    ),
    plain=(
        "VMware's example: a 24 GB virtual machine sends 24, then 8, then 3, "
        "then 1 GB, which is 36 GB in all. This page's sum gives the same 36."
    ),
    technical=(
        "VMware's 24 GB example (rounds of 24, 8, 3, 1 GB) sums to 36 GB, "
        "which is R / (1 - rho) at rho = 1/3."
    ),
    expert="VMware's 24/8/3/1 GB example = R / (1 - rho) at rho = 1/3: 36 GB.",
)

QUESTION_PROMPT = L(
    standard="Will a 100 GbE vMotion network halve the upgrade window?",
    novice=(
        "The vMotion network is 25 gigabit. If you replaced it with one four "
        "times as fast, would the whole upgrade take half as long?"
    ),
    plain="Would a network four times as fast halve the time the upgrade takes?",
    technical="Does moving vMotion from 25 GbE to 100 GbE halve the rolling-upgrade window?",
    expert="25 GbE to 100 GbE vMotion: is the window halved?",
)

QUESTION_EXPLANATION = L(
    standard=(
        "No. It saves about 9 minutes of 87, about 11%. The faster link "
        "shortens only the evacuation, which was 3 minutes of each host's 22. "
        "The reboot is 15 of them and does not use the network."
    ),
    novice=(
        "No. The upgrade gets about 9 minutes shorter out of 87, which is "
        "about a tenth. The network is only used while the virtual machines "
        "are being moved, and that was 3 minutes of each server's 22. Most of "
        "the time is the restart, 15 minutes, and a restart does not use the "
        "network at all."
    ),
    plain=(
        "No. It saves about 9 minutes out of 87. Only the move uses the "
        "network, and the move was 3 minutes of each server's 22."
    ),
    technical=(
        "No: about 9.4 of 87.1 minutes (10.8%). Evacuation falls from 179 s to "
        "38 s a host; the 900 s reboot is untouched."
    ),
    expert="No: 87.1 to 77.7 min, 10.8%. Only the 179 s evacuation scales.",
)

QUESTION_CHOICES = [
    "Yes, about half",
    "It saves about a quarter",
    "It saves about a tenth",
]

BASIS = (
    "How pre-copy works and vSAN's 60-minute repair timer are read from VMware. "
    "Every rate and time is an estimate, listed in the inputs table."
)

# --- the model ----------------------------------------------------------------------


def link_rate_gb_s(link_gbps: float, usable: float = USABLE_LINK_FRACTION) -> float:
    """GB/s of memory the vMotion network carries."""
    return link_gbps * usable / 8


def moved_gb(used_gb: float, rho: float) -> float:
    """Memory sent to move ``used_gb``: the geometric series of resent pages."""
    return used_gb / (1 - rho)


def host_turn(
    ram_gb: float,
    link_gbps: float,
    dirty_gb_s: float,
    reboot_s: float = REBOOT_S,
    write_mb_s: float = WRITE_MB_S,
    resync_gb_s: float = RESYNC_GB_S,
    checks_s: float = CHECKS_S,
    rejoin_s: float = REJOIN_S,
    used_fraction: float = USED_FRACTION,
) -> UpgradeTurn:
    used = ram_gb * used_fraction
    rate = link_rate_gb_s(link_gbps)
    rho = dirty_gb_s / rate
    converges = rho < 1
    away = reboot_s + rejoin_s
    missed = write_mb_s / 1000 * away
    if not converges:
        return UpgradeTurn(
            used_gb=round(used, 1), rate_gb_s=round(rate, 4), rho=round(rho, 4),
            converges=False, moved_gb=None, away_s=away, missed_gb=round(missed, 2),
            inside_repair_timer=away < REPAIR_TIMER_S, stages=[], total_s=None,
        )
    sent = moved_gb(used, rho)
    seconds = (sent / rate, reboot_s, rejoin_s, missed / resync_gb_s, checks_s)
    total = sum(seconds)
    return UpgradeTurn(
        used_gb=round(used, 1),
        rate_gb_s=round(rate, 4),
        rho=round(rho, 4),
        converges=True,
        moved_gb=round(sent, 1),
        away_s=away,
        missed_gb=round(missed, 2),
        inside_repair_timer=away < REPAIR_TIMER_S,
        stages=[
            UpgradeStage(id=id_, name=name, seconds=round(s, 1), share=round(s / total, 4))
            for (id_, name), s in zip(STAGE_NAMES, seconds)
        ],
        total_s=round(total, 1),
    )


def cluster_upgrade(hosts: int, turn: UpgradeTurn, used_fraction: float = USED_FRACTION) -> UpgradeCluster:
    """Every host takes the same turn, one after another."""
    rest = used_fraction * hosts / (hosts - 1)
    if turn.total_s is None:
        return UpgradeCluster(
            hosts=hosts, total_s=None, starts_s=[], reboot_share=None, network_share=None,
            rest_memory_share=round(rest, 4), rest_memory_fits=rest <= 1,
        )
    by_id = {s.id: s for s in turn.stages}
    return UpgradeCluster(
        hosts=hosts,
        total_s=round(hosts * turn.total_s, 1),
        starts_s=[round(i * turn.total_s, 1) for i in range(hosts)],
        reboot_share=by_id["reboot"].share,
        network_share=by_id["evacuate"].share,
        rest_memory_share=round(rest, 4),
        rest_memory_fits=rest <= 1,
    )


def verdict_id(turn: UpgradeTurn, cluster: UpgradeCluster) -> str:
    if not cluster.rest_memory_fits:
        return "memory-does-not-fit"
    if not turn.converges:
        return "never-converges"
    if not turn.inside_repair_timer:
        return "past-repair-timer"
    return "converges"


def row(link: int, ram: int, hosts: int = HOSTS) -> UpgradeRow:
    turn = host_turn(ram, link, DIRTY_GB_S)
    cluster = cluster_upgrade(hosts, turn)
    return UpgradeRow(
        link=link,
        ram=ram,
        used_gb=turn.used_gb,
        rho=turn.rho,
        evacuate_s=turn.stages[0].seconds,
        per_host_s=turn.total_s,
        cluster_s=cluster.total_s,
        reboot_share=cluster.reboot_share,
    )


def rows() -> list[UpgradeRow]:
    """The spec's two tables in one: three links by two host sizes."""
    return [row(link, ram) for link in LINKS for ram in (512, 1024)]


def question() -> UpgradeQuestion:
    before = cluster_upgrade(HOSTS, host_turn(RAM_GB, 25, DIRTY_GB_S)).total_s
    after = cluster_upgrade(HOSTS, host_turn(RAM_GB, 100, DIRTY_GB_S)).total_s
    return UpgradeQuestion(
        prompt=QUESTION_PROMPT,
        choices=QUESTION_CHOICES,
        answer=2,
        from_s=before,
        to_s=after,
        saved_s=round(before - after, 1),
        saved_share=round((before - after) / before, 4),
        explanation=QUESTION_EXPLANATION,
    )


def upgrade(request: UpgradeRequest) -> UpgradeResponse:
    turn = host_turn(request.ram, request.link, request.dirty, request.reboot * 60)
    return UpgradeResponse(
        request=request,
        turn=turn,
        cluster=cluster_upgrade(request.hosts, turn),
        rows=rows(),
        question=question(),
        inputs=INPUTS,
        links=list(LINKS),
        rams=list(RAMS),
        dirty_rates=list(DIRTY_RATES),
        reboots=list(REBOOTS),
        repair_timer_s=REPAIR_TIMER_S,
        intro=INTRO,
        verdicts=VERDICTS,
        floor_note=FLOOR_NOTE,
        precopy_note=PRECOPY_NOTE,
        basis=BASIS,
        sources=SOURCES,
    )
