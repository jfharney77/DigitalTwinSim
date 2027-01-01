"""One host with a machine in it, the two ways out to the store, and two strips of the machine's time."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DISK_CELLS, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("host", "host", "The host, a server that runs VMware vSphere", (2, 2, 57, 32.5), dict(
        novice="A real server in a rack. A layer of software called vSphere lets many virtual machines share it. Everything inside this frame happens in that one server.",
        standard="The server and its VMware vSphere. It stops a machine for a snapshot, and it lets other makers' pieces in or keeps them out.",
        expert="ESXi host.")),
    _r("machine", "machine", "The machine", (3.5, 6, 16, 12.5), dict(
        novice="The virtual machine that is being copied, with a shop's database in it. When it stands still, nobody can place an order.",
        standard="The virtual machine that is being copied. It holds an order database and is written to all night.",
        expert="Protected VM."), parent="host"),
    _r("detour", "vmware", "Second file for new writes", (3.5, 23.5, 16, 9.5), dict(
        novice="Only in VMware's way. While the disk is being copied, it may not change, so whatever is new goes into this file. It grows, and at the end it has to be folded back into the disk. That slows the "
               "machine down.",
        standard="The snapshot's extra file. It takes new writes while the disk is frozen, and has to be merged back afterwards.",
        expert="Delta VMDK; consolidated after the backup."), gauge="up", parent="host"),
    _r("disk", "machine", "Its disk", (25, 6, 15, 27), dict(
        novice="The disk of the machine, cut into forty pieces here. Yellow pieces are being copied tonight. On most nights only a few have changed.",
        standard="The virtual disk, drawn as 40 pieces. Yellow ones are copied by this backup: the changed ones, or all of them after a change of way.",
        expert="VMDK as 40 extents; changed or full."), grid=[5, DISK_CELLS // 5], parent="host"),
    _r("watcher", "dell", "Dell's piece in the host", (46, 6, 12, 10.5), dict(
        novice="A small piece of Dell's software that sits under the machine, in the host. It writes down which parts of the disk change and sends those to the store. The machine doesn't notice. It can only sit "
               "there if VMware's software lets it.",
        standard="The heart of Transparent Snapshots. It follows every write in the host, keeps a list of changed blocks and sends them to the store, with no snapshot of the machine.",
        expert="TSDM host component on VAIO, lightweight delta."), parent="host"),
    _r("vsphere", "host", "vSphere", (46, 17.7, 12, 6.3), dict(
        novice="Which version of VMware's software the host runs. It decides whether Dell's piece may work. With 9.0 it may not.",
        standard="The version under everything else. 8.0 lets Dell's piece work, 9.0 does not, and 9.1 does again with version 20.1 of the software.",
        expert="8.x: TSDM. 9.0: VADP only. 9.1: TSDM with PPDM 20.1."), parent="host"),
    _r("policy", "rule", "The policy says", (65, 2, 15, 7), dict(
        novice="The rule that a person wrote: which machine, how often, and which of the two ways. It is a wish. The version of vSphere can overrule it.",
        standard="The protection policy as the administrator wrote it. It names the way that is wanted, which is not always the way that is used.",
        expert="Policy setting, overridden when unsupported.")),
    _r("helper", "vmware", "The copy helper", (65, 23, 15, 10), dict(
        novice="Only in VMware's way. A program that reads the frozen disk and carries it to the store. In large companies there are several of them, and they need machines of their own.",
        standard="The VM Direct Engine in the role it has in VMware's way: it reads the frozen disk and sends it on. One is built in; many machines need more.",
        expert="VM Direct Engine as VADP proxy, embedded or external.")),
    _r("store", "store", "The backup store", (86, 2, 12, 31), dict(
        novice="Where the copies are kept, away from the host. If the machine is lost, it is brought back from here.",
        standard="The separate store for the copies, such as a Dell Data Domain.",
        expert="Protection storage.")),
    _r("minute", "time", "The minute in which the backup starts, a second to a field", (2, 38.5, 96, 8.5), dict(
        novice="Not a part. It is one minute of the machine, like a heart that beats once a second. Orange fields are seconds in which it stood still, yellow ones seconds in which it was slowed.",
        standard="Drawn here, not a part: sixty seconds from the start of the backup. Orange is standing still, yellow slowed, green full speed.",
        expert="60 s from job start: stun, degraded, normal."), grid=[60, 1]),
    _r("hour", "time", "The whole hour, a minute to a field", (2, 49, 96, 8.5), dict(
        novice="Not a part. It is the whole hour. Green minutes ran at full speed, yellow ones were slow, an orange one was lost.",
        standard="Drawn here, not a part: the hour in minutes, rounded. A stop of a second is too short to show.",
        expert="3,600 s in 60 s bins, rounded."), grid=[60, 1]),
]

ANATOMY = IdeaAnatomy(
    id="ppdm", name="PowerProtect Data Manager", tagline="Backup software for virtual machines, databases and files",
    height=59.5, left_caption="The machine that is copied", right_caption="Where the copies go",
    kind_labels={"host": "the host and its version", "machine": "the machine and its disk", "vmware": "used by VMware's way", "dell": "used by Transparent Snapshots", "rule": "the policy",
                 "store": "the store", "time": "time, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is backup software. It makes copies of computers that run inside other computers, called virtual machines, so that they can be brought back after an accident. The usual way to copy a running "
               "machine is to stop it for a moment. That is mostly too short to notice. On a machine with a lot to do it can be long: Dell describes a case of 59 seconds. This software has a second way. A small piece "
               "under the machine notes what changes and copies only that, and the machine goes on. The piece needs the permission of VMware's software below it. When a new version refused it, the backups quietly "
               "went back to the old way.",
        plain="Backup software for computers that run as software inside a bigger one. The usual way stops the machine for a moment, now and then for a long one. Dell's own way notes what changes and copies that while "
              "the machine goes on. It depends on the version of VMware below, and falls back by itself when that says no.",
        standard="PowerProtect Data Manager copies virtual machines in one of two ways. VMware's way stops the machine for a snapshot; one of Dell's support cases shows a stop of 59 seconds. Transparent Snapshots note changed "
                 "blocks in the host and copy those with no stop. They depend on the version of vSphere. On 9.0 the software returns to VMware's way by itself, whatever the policy says.",
        technical="Backup software with two data movers for VMware. VADP takes a VM snapshot and stuns the guest. TSDM tracks deltas in the host through VMware's I/O filter interface. vSphere 9.0 lacks support, so "
                  "policies are overridden to VADP with a full backup; 9.1 works again from version 20.1.",
        expert="PPDM: TSDM on VAIO against VADP. Override to VADP on vSphere 9.0; TSDM back with 9.1 and PPDM 20.1."),
    stats=[Stat(label="Two ways to copy", value="VMware's, or Transparent Snapshots"), Stat(label="Longest stop in Dell's article", value="59 seconds, one case"),
           Stat(label="Delay with Transparent Snapshots", value="up to 5 times less, by Dell"), Stat(label="Works on", value="vSphere 8, and 9.1 from version 20.1"),
           Stat(label="Doesn't work on", value="vSphere 9.0"), Stat(label="After a change of way", value="one full backup")],
)
