"""Two buildings with one array each, the line between them, the volume that lies on both, and a witness somewhere else."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SITE = dict(
    novice="One of the company's two buildings, with its own servers and its own storage.",
    standard="One of the two sites. Each could run everything if it had to.",
    expert="A metro site with hosts and one array.")
_MACHINES = dict(
    novice="Computers made of software that run on the servers here. Each square is one. Green runs, and orange has stopped because its disk is gone.",
    standard="The virtual machines at this site, one to a square, with room for all 100. Green runs, orange has stopped.",
    expert="VMs at this site, HA capacity for 100.")
_ARRAY = dict(
    novice="A PowerStore 1200T: a box as tall as two pizza boxes, full of flash drives, with two computers inside that back each other up.",
    standard="A PowerStore 1200T: two active nodes in 2U with 21 drive slots. It holds one whole copy of the volume.",
    expert="PowerStore 1200T, 2U, dual active nodes, 21 slots.")
_FLAG = dict(
    novice="What this side does when it hears nothing from the other. It was settled when the volume was made, and it can be changed only while everything works.",
    standard="The role of this side, preferred or not. It is a setting and not a part.",
    expert="Metro role: preferred or non-preferred.")

REGIONS = [
    _r("running", "ledger", "Machines running", (2, 2, 28, 9), dict(
        novice="A count drawn for this page, not a part. It says how many of the company's 100 machines are at work, in both buildings together.",
        standard="Drawn here, not a part: running machines at both sites together, out of 100.",
        expert="VMs up, both sites."), gauge="right"),
    _r("copies", "ledger", "Whole copies of the data", (70, 2, 28, 9), dict(
        novice="A count drawn for this page, not a part. It says in how many buildings the data is complete and up to date.",
        standard="Drawn here, not a part: the number of sites with a complete, current copy.",
        expert="Current, complete replicas.")),
    _r("witness", "witness", "Witness, in a third place", (36, 2, 28, 9), dict(
        novice="A small server somewhere else that listens to both buildings. It has no data. Its one job is to say who is still there when the two lose each other.",
        standard="A small service at a third site, reached by both arrays over the network. It only helps if it was in touch with both when the trouble began.",
        expert="Metro witness at a third site; used only while the session shows Engaged.")),
    _r("site-a", "site", "Building A", (2, 14, 34, 28), _SITE),
    _r("machines-a", "vm", "Machines in A", (3.2, 17.2, 13.6, 23.6), _MACHINES, grid=[10, 10], parent="site-a"),
    _r("array-a", "array", "PowerStore A", (21, 17.2, 13.8, 13), _ARRAY, parent="site-a"),
    _r("flag-a", "policy", "On silence, A", (21, 32, 13.8, 8.8), _FLAG, parent="site-a"),
    _r("link", "link", "Line between the buildings", (42, 17.2, 16, 13), dict(
        novice="The cable between the two buildings. Each thing that is saved crosses it before anyone is told that it is saved.",
        standard="The replication network between the sites. Dell allows at most 5 ms there and back.",
        expert="Replication link, ≤ 5 ms RTT.")),
    _r("restart", "vmware", "VMware", (42, 33, 16, 9), dict(
        novice="The program that runs the virtual machines in both buildings. When some stop, it starts them again where there is a disk for them.",
        standard="VMware watches the machines at both sites and starts stopped ones again wherever their disk can be reached.",
        expert="vSphere HA across a stretched cluster.")),
    _r("site-b", "site", "Building B", (64, 14, 34, 28), _SITE),
    _r("array-b", "array", "PowerStore B", (65.2, 17.2, 13.8, 13), _ARRAY, parent="site-b"),
    _r("flag-b", "policy", "On silence, B", (65.2, 32, 13.8, 8.8), _FLAG, parent="site-b"),
    _r("machines-b", "vm", "Machines in B", (83.2, 17.2, 13.6, 23.6), _MACHINES, grid=[10, 10], parent="site-b"),
    _r("volume", "volume", "One volume in two places: A's copy on the left, B's copy on the right", (2, 45, 96, 11), dict(
        novice="The data. It is one thing that lies in both buildings, so it is drawn as one long bar. A green half may be used. A blue half is whole and shut, a dark one is shut and falling behind, and an orange one has burned.",
        standard="The Metro Volume, drawn once because the servers see one volume. Each half is the copy on that side: green takes writes, blue is complete but closed, dark is closed and falling behind, orange is lost.",
        expert="Metro Volume, one identity on two arrays."), grid=[2, 1]),
]

ANATOMY = IdeaAnatomy(
    id="powerstore1200t", name="PowerStore 1200T", tagline="A storage array that can share one volume with a second array in another building",
    height=58, left_caption="Building A, the preferred side", right_caption="Building B",
    kind_labels={"ledger": "a count, not a part", "witness": "witness", "site": "buildings", "vm": "virtual machines", "array": "storage arrays", "policy": "a setting, not a part", "link": "the line", "vmware": "VMware",
                 "volume": "the data"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A PowerStore is a box that holds a company's data. Two of them in two buildings can hold the very same data at every moment, so that a fire in one costs nothing. The trouble is telling "
               "a fire from a cut cable. From inside building B both look the same: silence. If B carried on each time, a cut cable would leave two different versions of the truth. So B is told beforehand to "
               "give way. Then, if it really was a fire in A, B holds everything and does nothing. A third small server elsewhere, the witness, can tell the two apart.",
        plain="Two storage arrays in two buildings hold the same data. If they lose touch, only one may go on, and which one is settled beforehand. If that one has burned down, the other has stopped as "
              "well. A witness in a third place can tell it to go on.",
        standard="With Metro Volume two PowerStore arrays keep one volume in two sites, and both take writes. When they lose each other, the preferred side goes on and the other stops, because two "
                 "sides writing alone would end in two truths. If the preferred side was the one that was lost, everything stops beside a complete copy. A witness at a third site closes that hole. The "
                 "price is a wait on every write.",
        technical="Synchronous active/active volume with polarization to the preferred side. Loss of the preferred array needs a manual promote, or an engaged witness. At most 5 ms round trip.",
        expert="Metro Volume failure semantics on a pair of 1200T, with and without witness."),
    stats=[Stat(label="Size", value="2U, 21 drive slots"), Stat(label="Inside", value="two active nodes"), Stat(label="Most time between the arrays", value="5 ms, there and back"),
           Stat(label="Data lost when one side goes", value="none"), Stat(label="In this story", value="100 machines, 50 km"), Stat(label="Price", value="not on Dell's page")],
)
