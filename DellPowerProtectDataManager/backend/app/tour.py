"""The PowerProtect Data Manager tour: a copy that needs no pause, and the upgrade that takes it away."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "copied-without-a-pause"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk through a few nights of one computer that is copied while it works, and the minute in which it couldn't.",
            standard="Seven stops through the backups of one busy machine, from a stop of 59 seconds to none and back.", expert="VADP, TSDM, and a vSphere upgrade."),
    beats=[
        beat("the-machine", "A machine inside a host", "A computer inside a computer", ["host", "machine", "disk"], dict(
            novice="The large frame is a real server. The machine in it is a computer made of software, with a shop's database inside. People order things in it day and night.",
            standard="The frame is a server with VMware vSphere. In it runs one virtual machine with an order database that never rests.",
            expert="ESXi host, one busy SQL VM."), ms=18_000),
        beat("the-rule", "A rule for every night", "Someone writes down a rule", ["policy", "store"], dict(
            novice="Someone has written a rule: copy this machine every night into the store on the right. If the machine is ever lost, it comes back from there.",
            standard="A policy says that the machine is copied to the store every night, and which of two ways to use.",
            expert="Nightly policy to protection storage."), ms=16_000, whole=True),
        beat("a-short-stop", "The usual way takes a short stop", "The usual way, on a quiet machine", ["machine", "detour", "helper"], dict(
            novice="To copy the disk, the usual way holds the machine still for a moment, like people posing for a photograph. New writes go into a second file meanwhile. Tonight the stop is one second, a single "
                   "orange field.",
            standard="VMware's way stops the machine, freezes its disk and sends new writes to a second file. On a quiet night the stop is about a second.",
            expert="VADP on an idle VM: 1 s of stun."), whole=True),
        beat("a-long-stop", "A stop of 59 seconds", "The usual way, on a busy one", ["machine", "minute"], dict(
            novice="On a busy night the same stop takes 59 seconds. Nearly the whole minute is orange, and the shop is gone for that long. Dell describes such a case. The copy has to be made all the same, every "
                   "night, while orders keep coming in.",
            standard="On a busy night the stop lasts 59 seconds, as in one case that Dell describes. The machine drops off the network. The copy still has to be made every night, and there is no quiet hour.",
            expert="59 s of stun under load. No quiet window to move to."), whole=True, ms=26_000,
             question=question(L, dict(novice="How could a machine be copied that never holds still?",
                                       standard="How can a machine be copied that must never stand still?", expert="How to get a consistent image without a VM snapshot?"),
                               [(dict(novice="Copy it faster, so that the stop is shorter", standard="Copy faster, with a quicker store", expert="Faster proxies"), False),
                                (dict(novice="Watch from underneath, note what changes, and copy just that", standard="Note the changed blocks in the host and copy those", expert="Track deltas in the host"), True),
                                (dict(novice="Copy it once a week, when the shop is closed", standard="Copy it less often", expert="Longer interval"), False)],
                               dict(novice="The stop comes from holding the whole machine still. If somebody underneath keeps a list of changes, there is nothing to hold still for.",
                                    standard="The stop comes at the start, whatever the speed of the copy. A list of changes kept in the host makes the snapshot of the machine unnecessary.",
                                    expert="Stun is a cost of the snapshot and not of the transfer."))),
        beat(SIGNATURE_STEP_ID, "Copied without a pause", "Copied without a pause", ["watcher", "machine", "disk", "minute"], dict(
            novice="This is the other way. Dell's piece sits in the host, under the machine, and has kept a list all day. Only the yellow parts of the disk have changed, and only they travel to the store. The machine is "
                   "never asked to hold still. Look at the upper strip: no orange. It is slowed a little for three minutes, and the shop stays open.",
            standard="Dell's piece in the host has noted every changed block and sends those straight to the store. No snapshot of the machine is taken, so by Dell's account there is no stop. The 59 orange seconds "
                     "are gone, and 900 slow seconds have become 180.",
            expert="TSDM: host-side delta tracking, no VM snapshot. 59 s to 0, 900 s to 180 at Dell's best case."), whole=True, ms=36_000),
        beat("the-floor-changes", "The floor changes", "An upgrade underneath", ["vsphere", "watcher", "policy", "minute"], dict(
            novice="A month later the server gets a new version of VMware's software, and it doesn't let Dell's piece in. The rule on the right still says Transparent. The software quietly goes back to the usual way, the "
                   "backups succeed, and the shop stands still again. No light turns red.",
            standard="vSphere 9.0 locks Dell's piece out. The policy still says Transparent, the software uses VMware's way, and the first copy takes everything. All reports are green, and the 59 seconds are back.",
            expert="vSphere 9.0: override to VADP plus full. Success reported, stun returns."), whole=True, ms=30_000),
        beat("ask-before-upgrading", "Ask before you upgrade", "An upgrade underneath", ["vsphere", "store"], dict(
            novice="That is the price: this way of copying lives on a floor that belongs to somebody else. With vSphere 9.1 and a newer version of the backup software it works again. Before such an upgrade, ask what it does "
                   "to the backups, and look at how the first one was made. You can try the versions under the map on the first page.",
            standard="The transparent way depends on VMware. It works again on vSphere 9.1 with version 20.1. After any upgrade, check which way the first backup used. The versions can be tried under the map on the first "
                     "page.",
            expert="Dependency on VAIO support. 9.1 plus PPDM 20.1 restores it. Audit the data mover after upgrades."), whole=True, ms=24_000),
    ],
)
