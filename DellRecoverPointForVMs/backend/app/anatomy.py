"""The way of a write from the working machine to the copy, and the journal it passes through.

The journal and the part kept for tests are drawn to one scale: a square is a
gigabyte, and a row of twenty is one ordinary day.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("machine", "vm", "The working machine", (2, 2, 17, 13), dict(
        novice="The computer being protected. It is a virtual machine, so it is software running on a bigger server, but it does real work: here it takes a hospital's "
               "bookings.",
        standard="The protected virtual machine, on a VMware server.", expert="Production VM.")),
    _r("splitter", "engine", "Write copier", (23, 2, 11, 13), dict(
        novice="A small piece of software on the same server. Whenever the machine saves something, it passes on a second copy of it.",
        standard="Software on the VMware host that passes every write on a second time. Dell calls it the splitter.",
        expert="Hypervisor-level write splitter.")),
    _r("near-helper", "transfer", "Helper that sends", (38, 2, 11, 13), dict(
        novice="A small virtual machine whose only job is to collect the copied writes and send them away.",
        standard="A virtual appliance that gathers the writes and sends them to its partner at the other site.",
        expert="Source-side vRPA.")),
    _r("far-helper", "transfer", "Helper that receives", (58, 2, 12, 13), dict(
        novice="Its partner at the other end. It writes what arrives into the journal, in the right order.",
        standard="The appliance at the other site. It puts what arrives into the journal in the order it was written.",
        expert="Target-side vRPA; writes the journal.")),
    _r("copy", "replication", "The copy", (75, 2, 23, 13), dict(
        novice="A second machine just like the first, kept up to date and switched off. The time written in it is the moment it shows. It can be opened at an earlier "
               "moment, if the journal still reaches back that far.",
        standard="The copy of the machine. The reading is the moment it shows: usually the present, or an earlier one that somebody has asked for.",
        expert="Replica VM, imageable at any journaled point.")),
    _r("journal", "chunk", "The journal: one square, one gigabyte, newest at the top", (40, 21, 58, 22), dict(
        novice="A piece of disk of fixed size that holds the latest writes in order. A row is twenty gigabytes, which is one ordinary day of this machine. Yellow was "
               "written today, blue earlier. When it is full, the oldest squares are used again.",
        standard="80 GB of ordered writes, a row for each ordinary day. Yellow is today's, blue is older, dark is unused. When it is full, the newest overwrite "
                 "the oldest.",
        expert="Copy journal, history portion, 80 GB. FIFO once full."), grid=[20, 4]),
    _r("test-room", "chunk", "The rest of the journal, kept for tests on the copy", (40, 45.5, 58, 7.5), dict(
        novice="Somebody may start the copy to try something out. Whatever is saved during such a test goes here and is thrown away afterwards. If it fills up, the "
               "test can save nothing more.",
        standard="20 GB for what a test on the copy writes. When it is full, further test writes fail. The history is not touched.",
        expert="Image access log, 20% of the journal by default."), grid=[20, 1]),
    _r("reach", "ledger", "How far back you can go", (2, 21, 32, 10), dict(
        novice="The answer the customer cares about, counted in days. The bar is full at four days. It isn't a part you can touch; it follows from what is in the "
               "journal.",
        standard="Drawn here, not a part: the days between now and the oldest write still in the journal. Dell calls it the protection window. The bar is full at "
                 "four days.",
        expert="Protection window. Derived."), gauge="right"),
    _r("oldest", "ledger", "Oldest moment still kept", (2, 33, 32, 9), dict(
        novice="The first minute on the tape. Anything before it can't be brought back from here.",
        standard="The time of the oldest write in the journal. Earlier moments are gone.", expert="Tail of the journal.")),
    _r("asked", "ledger", "Moment somebody asks for", (2, 44, 32, 9), dict(
        novice="The minute you want to go back to. Green means it is still in the journal, orange that it is too long ago.",
        standard="The point in time picked for the copy: green while the journal covers it, orange when it no longer does.",
        expert="Requested image. Granted if at or after the tail.")),
]

ANATOMY = IdeaAnatomy(
    id="rp4vms", name="RecoverPoint for Virtual Machines", tagline="Software that keeps a copy of a virtual machine and every change made to it",
    height=55, left_caption="Where the work is done", right_caption="The other site",
    kind_labels={"vm": "the machine", "engine": "write copier", "transfer": "helpers", "replication": "the copy", "chunk": "the journal", "ledger": "a time, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Most backups are made once a night. If something is deleted in the afternoon, the morning's work goes with it. RecoverPoint works like a recording: it "
               "keeps a second copy of a computer, and beside it a list of every change, in order. So the copy can be wound back to any minute, for instance the "
               "one just before a mistake. The list has a fixed size. On quiet days several days fit in. A day with many changes can fill it alone, and then only that "
               "one day is left.",
        plain="RecoverPoint keeps a second copy of a virtual machine and a journal of every change in order. The copy can be shown as it was at any minute in the "
              "journal. The journal has a fixed size, so the more the machine writes, the fewer days it covers.",
        standard="RecoverPoint for Virtual Machines keeps a copy of a VMware machine and a journal of every write in order. Writes can be taken off the copy again, so "
                 "it can be opened at any moment the journal covers. The journal is a fixed number of gigabytes. At 20 GB a day, 80 GB of history is four days; "
                 "after one day of 80 GB it is one day, and the journal looks as full as before.",
        technical="Continuous, write-ordered replication of VMware VMs into a journal ahead of the replica, with apply and undo to any point in time. The "
                  "protection window is history capacity over change rate, so it must be sized for the busiest day, and a required window set to get an alert.",
        expert="Any-PIT journaled replication for vSphere. Window = 0.8 × journal / change rate. Occupancy stays at 100% while the window collapses."),
    stats=[Stat(label="Protects", value="virtual machines on VMware"), Stat(label="Copy may lag by", value="25 seconds, by default"),
           Stat(label="Journal of a new copy", value="10 GB, by default"), Stat(label="Journal in this story", value="100 GB, 80 of them history"),
           Stat(label="An ordinary day", value="20 GB of writes"), Stat(label="The busy day", value="80 GB of writes")],
)
