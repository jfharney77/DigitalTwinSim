"""Fault Resilient Memory drawn as a house: forty rooms, one program under them, and its footing.

On the right is the same memory as the server sees it, eight gigabytes to a square.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("machines", "guests", "Forty virtual machines", (2, 2, 58, 22), dict(
        novice="Forty computers that exist only as programs, all on this one server. Each square is one, like a room in a house. Green is running, orange has been hit, dark has stopped.",
        standard="The guests: forty virtual machines of 9 GB each in this story. Green runs, orange has lost a spot of its memory, dark has stopped.",
        expert="40 VMs, 9 GB each, in unmirrored memory."), grid=[10, 4]),
    _r("hypervisor", "program", "Hypervisor, the program under them", (2, 28.5, 58, 8), dict(
        novice="A small program that shares the server out among the forty and keeps them apart. If it stops, all of them stop, whatever state they were in.",
        standard="The program that all the machines run on, VMware ESXi for example. It has to know of this setting, so that it moves into the protected part.",
        expert="ESXi, with reliable memory support. Places its critical memory in the FRM zone.")),
    _r("footing", "footing", "The memory it stands on", (2, 41, 27, 11), dict(
        novice="The piece of memory in which the hypervisor lives. Without the setting it is there once, like all the rest. With it, everything in here is written a second time next door.",
        standard="The protected part, at the lowest end of the memory. With the setting on it is 64 GB, and the hypervisor keeps its critical data there.",
        expert="Fault resilient zone, from the lowest address up.")),
    _r("copy", "footing", "The copy", (33, 41, 27, 11), dict(
        novice="A second foundation behind the first. It holds the same data at every moment. If a spot breaks in the first, this one answers, and nobody notices.",
        standard="The same 64 GB again. Every write goes to both, and when a spot in the first can't be read, the copy answers. It can't be used for anything else.",
        expert="Mirror of the zone. Not addressable, and the whole overhead.")),
    _r("memory", "modules", "All the memory, 8 GB to a square", (65, 2, 33, 34.5), dict(
        novice="The same memory, as sixteen modules in the server hold it. Yellow is what the hypervisor stands on, blue is the copy, green is ordinary memory, and orange is the spot that has broken.",
        standard="Sixteen modules of 32 GB. Yellow is kept twice, blue is the copy, green is ordinary, orange is the broken spot. A broken spot is far smaller than a square.",
        expert="16 × 32 GB. Yellow: zone. Blue: mirror. Green: unmirrored."), grid=[8, 8]),
    _r("setting", "setting", "Setting in the BIOS", (65, 41, 15, 11), dict(
        novice="A line in the menu that a server shows when it starts. It is off when the server arrives. Turning it on means starting the server again.",
        standard="Memory Operating Mode in the BIOS, the server's start-up menu. Fault Resilient Mode is off by default and is offered only with the right number of modules.",
        expert="Memory Operating Mode: FRM or NUMA FRM, with a size in percent.")),
    _r("usable", "level", "Memory left to use", (83, 41, 15, 11), dict(
        novice="Not a part. It shows how much of the memory can still be used. What is missing at the top is the copy.",
        standard="Drawn here, not a part: the installed memory without the copy.",
        expert="Installed less mirror."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="frm", name="PowerEdge Fault Resilient Memory", tagline="A setting that keeps the hypervisor's memory twice",
    height=54, left_caption="The house: guests above, footing below", right_caption="The same memory, square by square",
    kind_labels={"guests": "the guests", "program": "the program under them", "footing": "its memory", "modules": "memory modules", "setting": "the setting", "level": "a level, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server can run forty virtual machines at once, and one small program underneath carries them all. If a spot of memory breaks under that program, all forty go down. This setting, which is built into "
               "many Dell servers, keeps that program's memory twice. If a spot breaks there, the copy steps in and nobody notices. The forty machines themselves are not kept twice. It is the house that is "
               "insured, and not the guests.",
        plain="A setting on Dell servers that keeps a small part of the memory twice, for the one program that all the virtual machines depend on. A fault there no longer stops the server. A fault in one of the "
              "machines still hits that machine.",
        standard="Fault Resilient Memory keeps an eighth or a quarter of a server's memory as a copy, and the hypervisor lives in the part that is copied. An error there, which used to stop the server and all its machines, "
                 "is answered from the copy. The guests' own memory is there once, as before. Of 512 GB, 448 can still be used.",
        technical="Address range mirroring for the hypervisor, 12.5% or 25% overhead, set in the BIOS, with ESXi's reliable memory on the other side. Needs 8 or 16 DIMMs per processor on the R960. Guest pages are "
                  "not covered unless admitted one by one.",
        expert="FRM: partial mirror under the hypervisor. Host survives a UE in the zone; guests carry their own risk."),
    stats=[Stat(label="Copy takes", value="12.5% or 25% of the memory"), Stat(label="Of 512 GB you can use", value="448 GB, with 12.5%"), Stat(label="Protects", value="the hypervisor"),
           Stat(label="Modules a processor", value="8 or 16, on the R960"), Stat(label="License", value="vSphere Enterprise or Enterprise Plus"), Stat(label="As delivered", value="off")],
)
