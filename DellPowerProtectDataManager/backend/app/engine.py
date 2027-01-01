"""One hour in the life of a machine that is being copied: at full speed, slowed, or standing still.

Which way a copy is made is worked out from the policy *and* from the floor under
the machine. The policy alone never decides it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CARRIES_IT, CHANGED_CELLS, DISK_CELLS, GENTLER, HOUR_S, SLOW_S, STILL_S
from .leveling import L

ACT_PHASE = "still"
ACT_TITLE = "One hour of a machine that is being copied"
INTRO = L(
    novice="A backup is a second copy, kept for a bad day. To copy a computer that is running, the usual way is to stop it for a moment, like asking people to hold still for a photograph. This software "
           "has another way that lets it go on. Watch what happens to one hour of the machine, and what an upgrade underneath can do to it.",
    standard="VMware's way of copying a running machine stops it for a moment. PowerProtect Data Manager can use a small piece in the host that notes which blocks change, and the machine goes on. "
             "It depends on the version of vSphere below it, and when that says no, the software returns to the old way by itself.",
    expert="VADP stun against TSDM, 3,600 s of one VM. vSphere 9.0 forces VADP whatever the policy says.")

NONE, VMWARE, TRANSPARENT = "none", "vmware", "transparent"


def way(policy: str, vsphere: str) -> str:
    """The way a copy is really made: the policy's wish, if the host's version can carry it."""
    if policy == TRANSPARENT and not CARRIES_IT[vsphere]:
        return VMWARE
    return policy


def first_copy(before: str, now: str) -> str:
    """What the first backup after a change of way copies."""
    return "changes" if before == now else "everything"


def hour(used: str, machine: str) -> tuple[int, int, int]:
    """Seconds at full speed, slowed and standing still in the hour of a backup."""
    slow = {NONE: 0, VMWARE: SLOW_S[machine], TRANSPARENT: SLOW_S[machine] // GENTLER}[used]
    still = STILL_S[machine] if used == VMWARE else 0
    return HOUR_S - slow - still, slow, still


def book(used: str, machine: str):
    full, slow, still = hour(used, machine)
    return ledger("One hour of the machine", "s", [("At full speed", full), ("Slowed", slow), ("Standing still", still)], "Seconds in an hour", "illustrative")


def _strips(used: str, machine: str) -> list:
    """The hour in minutes, and the minute in which the backup starts in seconds."""
    full, slow, still = hour(used, machine)
    minutes, stopped = round(slow / 60), round(still / 60)
    return [
        look("minute", f"{still} s still" if still else "beats on", tone="warn" if still > 1 else "good",
             cells=[("warn", still), ("on" if used != NONE else "good", 60 - still)]),
        look("hour", f"{full:,} s at full speed", tone="warn" if still > 1 else "good",
             cells=[("good", 5), ("warn", stopped), ("on", minutes), ("good", 60 - 5 - stopped - minutes)]),
    ]


_NAMES = {TRANSPARENT: "Transparent", VMWARE: "VMware's way", NONE: "no backup"}


def _step(label: str, when: str, policy: str, vsphere: str, machine: str, prose: dict[str, str], *, before: str | None = None, hold: int = 4) -> dict:
    used = way(policy, vsphere)
    _, slow, still = hour(used, machine)
    copied = first_copy(before if before is not None else used, used)
    moved = DISK_CELLS if copied == "everything" else CHANGED_CELLS
    beat_text = "never stops" if not still else (f"still for {still} s")
    looks = [
        look("machine", beat_text, tone="warn" if still > 1 else "good"),
        look("policy", _NAMES[policy], tone="off" if policy == NONE else "second"),
        look("vsphere", vsphere, tone="warn" if policy != used else "good"),
        look("disk", "" if used == NONE else ("everything" if moved == DISK_CELLS else "changes only"), tone="off" if used == NONE else "on",
             cells=[("on", moved), ("off", DISK_CELLS - moved)] if used != NONE else [("off", DISK_CELLS)]),
        look("watcher", {TRANSPARENT: "notes changes", VMWARE: "locked out" if policy != used else "not used", NONE: "not used"}[used],
             tone="on" if used == TRANSPARENT else ("warn" if policy != used else "off")),
        look("detour", "new writes" if used == VMWARE else "none", tone="second" if used == VMWARE else "off", fill=(0.7 if machine == "busy" else 0.2) if used == VMWARE else 0),
        look("helper", "copies" if used == VMWARE else "idle", tone="on" if used == VMWARE else "off"),
        look("store", "one more copy" if used != NONE else "no new copy", tone="good" if used != NONE else "off"),
        *_strips(used, machine),
    ]
    lines = []
    if used == NONE:
        lines = [line("machine", "disk", tone="second", weight=0.2)]
    elif used == VMWARE:
        lines = [line("machine", "detour", tone="second", weight=0.2), line("detour", "disk", tone="second", weight=0.2), line("disk", "helper", tone="on", weight=0.5),
                 line("helper", "store", tone="on", weight=0.5)]
    else:
        lines = [line("machine", "disk", tone="second", weight=0.2), line("disk", "watcher", tone="on", weight=0.3), line("watcher", "store", tone="on", weight=0.3)]
    lit = {NONE: ["machine", "disk"], VMWARE: ["machine", "detour", "disk", "helper", "store"], TRANSPARENT: ["machine", "disk", "watcher", "store"]}[used]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[*lit, "policy", "vsphere", "minute", "hour"], looks=looks, lines=lines, hold=hold, book=book(used, machine),
                readouts=[readout("the policy says", _NAMES[policy]), readout("the way it is done", _NAMES[used]),
                          readout("this backup copies", {NONE: "nothing"}.get(used, copied))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A computer inside a computer", dict(
            novice="The machine on the left isn't a box you can touch. It is a virtual machine, a computer that exists as software inside a bigger one, the host. It has a disk, and that is a file as well. "
                   "This one runs a shop's database, and people place orders in it all night.",
            standard="A virtual machine with its disk, inside a host that runs VMware vSphere. This one holds an order database that is written to at every hour.",
            expert="One VM on an ESXi host, SQL Server, write-heavy at night."),
             when="any evening", lit=["host", "machine", "disk", "vsphere"], looks=[look("machine", "runs", tone="good"), look("vsphere", "8.0", tone="good")],
             lines=[line("machine", "disk", tone="second", weight=0.2)]),
        step(L, SETUP, "Someone writes down a rule", dict(
            novice="The person in charge writes a rule once: copy this machine every night, and keep the copy over there in the store. The software does the rest. The rule also says how the copy is made, "
                   "and there are two ways.",
            standard="In PowerProtect Data Manager the administrator writes a policy: which machines, how often, where to, and which of two ways to use. The copies go to a separate store.",
            expert="PPDM policy: schedule, target, data mover (VADP or TSDM)."),
             when="set up once", lit=["policy", "store", "watcher", "helper"], looks=[look("policy", "every night", tone="second"), look("store", "ready", tone="good")]),
        _step("A night with no backup", "Monday, 02:00", NONE, "8.0", "busy", dict(
            novice="First an ordinary hour. The strip below shows it, a minute to a field, and all of it is green: full speed. The strip above it shows one single minute, a second to a field, like a heart "
                   "that beats once a second.",
            standard="The hour from two to three with no backup: 3,600 seconds at full speed. The upper strip is one minute in seconds, the lower one the hour in minutes.",
            expert="Baseline: 3,600 s, no stun."), hold=3),
        _step("The usual way, on a quiet machine", "Tuesday, 02:00", VMWARE, "8.0", "quiet", dict(
            novice="VMware's usual way: the machine is stopped, its half-finished work is written out, and it goes on. The disk is left alone while it is copied, and new writes go to a second file for the time "
                   "being. This night there is little to do. The stop lasts a second, and nobody notices.",
            standard="VMware's way takes a snapshot. The machine stands still while its memory is written out, new writes go to a second file, and the helper copies the frozen disk. On a quiet machine the stop is "
                     "about a second.",
            expert="VADP: quiesce and stun, delta file, backup by the VM Direct Engine. 1 s here."), before=VMWARE),
        _step("The usual way, on a busy one", "Friday, 02:00", VMWARE, "8.0", "busy", dict(
            novice="The same way, on a night full of orders. The machine has a lot half finished, and the stop takes 59 seconds. Orange shows them. For a minute the shop doesn't answer, and its customers see an "
                   "error. The number comes from a case that Dell describes. It is one case, and most stops are short.",
            standard="The same backup on a busy night. The stop lasts 59 seconds, a figure from one of Dell's support articles, and the machine drops off the network. This is one case and not the rule. Then the second file "
                     "has to be folded back in, and the machine is slow for a while.",
            expert="59,022,933 µs of stun, from KB 000215441. An outlier, but real."), before=VMWARE),
        _step("Copied without a pause", "the next Friday, 02:00", TRANSPARENT, "8.0", "busy", dict(
            novice="Now the other way. Under the machine sits a small piece from Dell that notes which parts of the disk change, six of forty here. Only those are sent to the store. The machine is not stopped at all. "
                   "It is a little slow for three minutes, by Dell's own figures, and the heart beats on.",
            standard="Transparent Snapshots: a piece in the host notes changed blocks and sends them straight to the store. No snapshot of the machine is taken, so there is no stop. Dell measured up to five times less "
                     "delay, which would make 180 slow seconds of the 900.",
            expert="TSDM via VAIO filter: no VM snapshot, no stun by Dell's account; latency impact up to 5 times lower."), before=TRANSPARENT, hold=6),
        _step("An upgrade underneath", "a month later, 02:00", TRANSPARENT, "9.0", "busy", dict(
            novice="The company has moved its hosts to vSphere 9.0. This version doesn't let Dell's piece in. The rule still says Transparent, but the software goes back to the old way by itself, and starts by copying "
                   "everything again. The backups succeed, so nothing turns red. And at two in the morning the shop stands still for a minute once more.",
            standard="The hosts now run vSphere 9.0, under which Dell's piece doesn't work. The policy still says Transparent Snapshots. The software uses VMware's way all the same, and begins with a full backup. Every "
                     "backup is reported as good, and the stops are back.",
            expert="vSphere 9.0: no TSDM. PPDM overrides to VADP and runs a full. Jobs succeed; the stun returns. 9.1 with PPDM 20.1 restores TSDM."), before=TRANSPARENT, hold=5),
    ])


def _answer(policy: str, vsphere: str, machine: str):
    used = way(policy, vsphere)
    full, slow, still = hour(used, machine)
    if policy != used:
        said, tone = (f"The policy says Transparent Snapshots, but vSphere {vsphere} doesn't allow them. The software goes back to VMware's way by itself, and the machine stands still for "
                      f"{still} {'second' if still == 1 else 'seconds'}."), "warn"
    elif used == VMWARE:
        said, tone = f"The machine stands still for {still} {'second' if still == 1 else 'seconds'} and is slow for {slow // 60} minutes.", "warn" if still > 1 else "on"
    else:
        said, tone = f"The machine is not stopped. It is slow for {slow // 60} minutes.", "good"
    return book(used, machine), said, tone


WHAT_IF = what_if(
    "Choose the rule and the floor",
    L(novice="Choose what the rule says, which version of vSphere the host runs and how busy the machine is. Find the case where the rule says one thing and something else happens.",
      standard="Choose the policy, the version of vSphere and the load. On 9.0 the policy no longer decides.",
      expert="Policy × vSphere × load. 9.1 needs PPDM 20.1."),
    [("policy", "The policy says", [("VMware's way", VMWARE), ("Transparent Snapshots", TRANSPARENT)], 1),
     ("vsphere", "The host runs", [("vSphere 8.0", "8.0"), ("vSphere 9.0", "9.0"), ("vSphere 9.1, with version 20.1 of the software", "9.1")], 0),
     ("machine", "The machine is", [("Quiet at night", "quiet"), ("Busy all night", "busy")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Copying, which slows the machine",
    second="The policy, and new writes set aside",
    good="At full speed",
    warn="Standing still, or locked out",
    ledger={"At full speed": "good", "Slowed": "on", "Standing still": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
