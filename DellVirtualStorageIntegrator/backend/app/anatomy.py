"""One shelf in two books: VMware's above, the array's below, and the two ways from one to the other between them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SHELF_TB
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("windows-book", "book", "Windows's own book", (2, 2, 15, 16), dict(
        novice="A third list, kept by Windows inside one of the virtual computers. It says which files that computer has deleted. Whether VMware ever hears of it depends on how the computer's disk was made.",
        standard="The file system inside one virtual machine. On a thin virtual disk Windows passes its deletions on to VMware. On a thick one, as in this story, they stay here.",
        expert="Guest file system. In-guest unmap works on thin VMDKs only.")),
    _r("vmware-book", "book", "VMware's book: the shelf, twenty places of 1 TB", (22, 2, 54, 16), dict(
        novice="The shelf as VMware sees it. Yellow places are taken by virtual computers and green ones are free. Deleting a virtual computer changes this picture at once, and only this one.",
        standard="VMware's record of the 20 TB. Yellow is in use and green is free. A deletion shows here immediately.",
        expert="VMFS datastore view: allocated against free blocks."), grid=[SHELF_TB, 1]),
    _r("vmware-person", "people", "Person at VMware", (81, 2, 17, 16), dict(
        novice="The person who looks after the virtual computers. They see the upper shelf, and with the plug-in they can also do something about the lower one.",
        standard="The VMware administrator, who sees VMware's figure and works with the plug-in.", expert="vSphere admin.")),
    _r("old-machines", "machine", "Old virtual machines", (2, 23, 15, 9), dict(
        novice="A few virtual computers that nobody needs any more. Together they fill four of the twenty places.", standard="4 TB of virtual machines that are deleted on Friday.", expert="4 TB of VMDKs to be deleted.")),
    _r("slow-reader", "way", "VMware reads it out by itself", (22, 23, 24, 9), dict(
        novice="A quiet helper inside VMware. It reads the crossed-out places to the storage machine, a few at a time, day and night. It needs no plug-in and no person.",
        standard="VMware's own background job. In its standard setting it reports 25 to 50 MB of deleted space a second. It works on the newer VMware volumes, called VMFS 6.",
        expert="Automatic VMFS 6 unmap, low priority, 25 to 50 MB/s.")),
    _r("plug-in", "product", "Virtual Storage Integrator", (52, 23, 24, 9), dict(
        novice="The product this page is about. It is an extra part of VMware's screen, made by Dell. One of its buttons reads all the crossed-out places to the storage machine now, or every week.",
        standard="Dell's plug-in for VMware's screen. It makes, watches and protects storage on Dell's arrays, and it starts the return of deleted space at once or on a schedule.",
        expert="VSI, a remote vSphere Client plug-in on its own appliance. Runs reclaim tasks per datastore.")),
    _r("schedule", "setting", "When it runs", (81, 23, 17, 9), dict(
        novice="A setting in the plug-in: now, every day, every week or every month. Read in the guide for an older version.", standard="Run now, daily, weekly or monthly, one task for each volume, as the guide for version 7.4 describes it.",
        expert="Task schedule, one per datastore (7.4 guide).")),
    _r("other-servers", "machine", "Other servers that need space", (2, 36, 15, 16), dict(
        novice="Other computers in the company that would like some of the free space. They can only get what the storage machine itself knows to be free.",
        standard="Everyone else who draws on the same array. They get only what the array counts as free, whatever VMware shows.", expert="Other hosts on the same pool.")),
    _r("array-book", "book", "The array's book: the same twenty places", (22, 36, 54, 16), dict(
        novice="The same shelf as the storage machine sees it. Yellow is in use and green is free. Orange means that VMware or Windows has no use for the place any more, and that nobody has told the storage machine. It can't see the difference, only you can.",
        standard="The array's record of the same 20 TB. Orange places are deleted above and still held here. The array itself can't tell them from yellow ones.",
        expert="Array allocation. Orange is dead space, indistinguishable from live data to the array."), grid=[SHELF_TB, 1]),
    _r("array-person", "people", "Person at the array", (81, 36, 17, 16), dict(
        novice="The person who looks after the storage machine and buys more disks when it is full. They see only the lower shelf.", standard="The storage administrator, who sees the array's figure and has to buy when it runs out.", expert="Storage admin.")),
]

ANATOMY = IdeaAnatomy(
    id="vsi", name="Virtual Storage Integrator", tagline="A plug-in that manages Dell storage from inside VMware's screen",
    height=54, left_caption="Machines that use the shelf", right_caption="People who look after it",
    kind_labels={"book": "a record of the space", "people": "people", "machine": "machines", "way": "VMware's own way", "product": "the plug-in", "setting": "a setting"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company has virtual computers, which are run by a program called VMware, and a big storage machine that holds them. Both keep a list of which space is taken. When a virtual computer is deleted, VMware strikes it off its own list, and the storage machine "
               "goes on keeping the space, because nobody told it. VMware does pass the news on by itself, but slowly. The Virtual Storage Integrator is an add-on to VMware's screen that can pass it on at once. What it can't pass on is something that VMware itself hasn't heard.",
        plain="VMware runs virtual computers, and a storage machine holds them. Each has its own list of free space, and deleting changes only VMware's list. Dell's add-on lets the person at VMware bring the other list up to date at once, not over a day or two. It can only report what VMware knows.",
        standard="The Virtual Storage Integrator is a plug-in for VMware's management screen. It makes and looks after volumes on Dell's arrays, and it can return deleted space to them. In the example 4 TB are deleted. VMware shows them as free at once and the array does not. VMware's own background job "
                 "needs 44 hours to tell it, and the plug-in is done that evening. Files deleted inside a machine with a thick virtual disk stay unknown to both.",
        technical="VSI 10.x, a remote vSphere Client plug-in for PowerStore, PowerMax, PowerFlex, Unity and XtremIO. Space reclamation per datastore, now or scheduled. Against it: automatic VMFS 6 unmap at 25 to 50 MB/s, or 44 h for 4 TB. In-guest unmap needs thin VMDKs.",
        expert="VSI: on-demand unmap from the vSphere Client. 4 TB tonight against 44 h at low priority. Blind to thick-VMDK guest deletes."),
    stats=[Stat(label="What it is", value="A plug-in with a small virtual machine of its own"), Stat(label="Newest version seen", value="10.11.1.0"), Stat(label="Dell storage", value="PowerStore, PowerMax, PowerFlex, Unity, XtremIO"),
           Stat(label="VMware's own speed", value="25 to 50 MB a second, standard setting"), Stat(label="In the example", value="4 TB: 44 hours alone, one evening with the plug-in")],
)
