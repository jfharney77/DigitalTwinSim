"""The way from a button to a drive: management chip, helper, processor, drive, and a hand at the handle."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("idrac", "chip", "Prepare to Remove button", (2, 2, 18, 15), dict(
        novice="A button on the server's management page. A small chip of its own, called iDRAC, shows this page, even when the server's own system is off. The chip can't let go of a drive by itself. It can "
               "only ask.",
        standard="A button in the iDRAC, the management chip that every PowerEdge server has. The chip doesn't control the drive's traffic, so it passes the request to the operating system.",
        expert="iDRAC, Storage, Physical Disks: Prepare to Remove. Executed by iSM in the host OS.")),
    _r("waiting-jobs", "chip", "Other jobs in the queue", (2, 21, 18, 13), dict(
        novice="Things that the management chip still has to do, such as an update. As long as one is waiting, the button can't be used.",
        standard="Jobs that are waiting in the iDRAC. While there are any, the request can't be started.",
        expert="Pending iDRAC jobs grey out Apply Now.")),
    _r("event-log", "chip", "The server's log", (2, 41, 18, 11), dict(
        novice="A diary that the server keeps by itself. It says whether the drive was released or not, so you can look it up afterwards.",
        standard="The Lifecycle Log. The result of the request is written here. On two models an entry about the removal can be ignored.",
        expert="Lifecycle Log: ISM0024 ready, ISM0025 failed.")),
    _r("operating-system", "system", "Operating system", (26, 2, 24, 34), dict(
        novice="The main program of the server, such as Windows or Linux. Everything that goes to a drive goes through it.",
        standard="Windows, Linux or VMware ESXi. It alone knows what is still on its way to a drive.",
        expert="Host OS: owns the NVMe driver and the page cache.")),
    _r("helper", "program", "Helper program", (28, 6, 20, 12), dict(
        novice="A small program from Dell that somebody has to install in the operating system. It receives the request, checks that the drive isn't in use and lets go of it.",
        standard="The iDRAC Service Module. It takes the request from the management chip, checks that the drive is idle and releases it. It isn't there unless somebody installed it.",
        expert="iSM 6.x on 17G: Windows, Linux, ESXi. Performs the idle check and the detach."), parent="operating-system"),
    _r("memory", "program", "Writes in memory", (28, 21.5, 20, 13), dict(
        novice="Things that a program has written and that are still in the server's memory. One square stands for ten. Yellow ones are waiting. Orange ones are lost.",
        standard="Writes in memory, one square for ten. Yellow is on its way to the drive, orange is lost.",
        expert="Dirty pages, ten writes per square."), parent="operating-system", grid=[10, 1]),
    _r("processor", "computing", "Processor", (57, 20, 12, 16), dict(
        novice="The part that does the computing. The fast drive is connected straight to it, as a graphics card would be.",
        standard="The processor. An NVMe drive uses its PCIe lanes directly, like a graphics card.",
        expert="CPU root port for the NVMe bay.")),
    _r("status-lamp", "lamp", "Status lamp", (76, 2, 22, 6.5), dict(
        novice="A small lamp on the drive. When it blinks after the request, the drive may be pulled. A second lamp flickers with traffic, and that one doesn't mean anything of the kind.",
        standard="The drive's status lamp. The blinking after a request is the sign that it is safe to pull. The other lamp on the drive only shows traffic.",
        expert="Status LED: safe-to-remove pattern. Not the activity LED.")),
    _r("fast-drive", "nvme", "Fast drive with a handle", (76, 10.5, 22, 25.5), dict(
        novice="A fast drive at the front of the server. One square stands for ten writes: green ones have arrived, empty ones are still expected, and orange ones never came.",
        standard="An NVMe drive in the front bay, one square for ten writes. Green has landed, black is expected, orange never arrived.",
        expert="U.2 or E3.S NVMe device. Controller on board."), grid=[10, 10]),
    _r("hand", "hand", "A hand at the handle", (76, 41, 22, 11), dict(
        novice="The person in front of the server with a new drive in the other hand. Not a part of the server.",
        standard="Drawn here, not a part: the person who changes the drive.",
        expert="Field technician.")),
    _r("raid-card", "card", "Controller card", (26, 41, 24, 11), dict(
        novice="For comparison: the card that stands between an older disk and the system. It stays in the server when a disk is pulled, and it can explain to the system what happened.",
        standard="For comparison: the controller in front of older disks. It stays when a disk is pulled and answers for it.",
        expert="HBA or PERC in front of SAS and SATA. Persists across drive removal.")),
    _r("old-disk", "disk", "Older disk", (57, 41, 12, 11), dict(
        novice="For comparison: a disk of the older kind, behind a card.",
        standard="For comparison: a SAS or SATA disk behind a controller.",
        expert="SAS or SATA drive.")),
]

ANATOMY = IdeaAnatomy(
    id="prepare-to-remove", name="PowerEdge Prepare to Remove", tagline="A button that asks the system to let go of a fast drive before it is pulled",
    height=54, left_caption="Management", right_caption="Front of the server",
    kind_labels={"chip": "management chip", "system": "operating system", "program": "inside the operating system", "computing": "processor", "lamp": "lamp on the drive", "nvme": "fast drive",
                 "hand": "a person, not a part", "card": "controller card", "disk": "older disk"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server's drives can be changed while it runs. With the fast kind that is only safe if nobody is writing to it any more. A button on the server's management page asks the operating system to let "
               "go of the drive, and a lamp on the drive blinks when it may be pulled. The button can't do this alone. It needs a small helper program inside the operating system, and somebody must have "
               "installed it before.",
        plain="Before you pull a fast drive from a running server, stop what uses it and press Prepare to Remove. When the lamp blinks, you can pull. It works only if Dell's helper program is installed in "
              "the operating system.",
        standard="An NVMe drive hangs directly on the processor, so nothing covers for it when it is pulled in the middle of a write. Prepare to Remove, a button in the iDRAC, asks a helper in the operating "
                 "system to check that the drive is idle and to release it. Then a lamp blinks. Without the helper, the iDRAC Service Module, the button has no effect.",
        technical="Orderly removal of NVMe devices through iDRAC and iSM. The device must be idle and must not hold the OS. Runs in real time only, not with pending jobs, not for add-in cards. ESXi needs VMware's "
                  "own steps first.",
        expert="iDRAC to iSM to OS detach, then the safe-to-remove LED pattern. No iSM, no orderly removal from iDRAC."),
    stats=[Stat(label="What it needs", value="the iDRAC Service Module, running in the operating system"), Stat(label="Systems", value="Windows, Linux and VMware ESXi"),
           Stat(label="Refused for", value="a busy drive, or one that holds the system"), Stat(label="Sign that it is safe", value="the status lamp blinks"),
           Stat(label="When", value="at once, and only with no other job waiting"), Stat(label="Not for", value="drives that are cards in a slot")],
)
