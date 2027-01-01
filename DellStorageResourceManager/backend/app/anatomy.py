"""Departments on the left, arrays in the middle, and the program under both.

A line from a department to the arrays is a volume, as thick as it is large. The
program reaches up to both ends and joins what they say.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _department(id: str, label: str, y: float, story_novice: str, story: str, expert: str) -> IdeaRegion:
    return _r(id, "department", label, (3.5, y, 21, 7.5), dict(
        novice=story_novice + " The bar shows how much of what it was given is filled.", standard=story + " The bar is what is written, out of what was handed out.", expert=expert),
        parent="servers", gauge="right")


REGIONS = [
    _r("servers", "server", "Servers of four departments", (2, 2, 24, 38), dict(
        novice="The computers of four departments. Each sees its volume as a disk and knows how full that disk is. It doesn't know which cabinet the disk really lives in.",
        standard="The servers that use the volumes. Each knows how full its own disks are and nothing of what lies behind them.",
        expert="Hosts by department: used capacity, no view of the array.")),
    _department("web-shop", "Web shop", 6, "The web shop asked for plenty of room when it opened.", "The web shop: 240 TB handed out, 170 written.", "240 TB allocated, 170 used."),
    _department("sales", "Sales", 14.5, "Sales has the largest piece and uses a bit more than half of it.", "Sales: 260 TB handed out, 150 written.", "260 TB allocated, 150 used."),
    _department("finance", "Finance", 23, "Finance keeps its books here, and an empty work area that it needs once a year.",
                "Finance: 160 TB handed out, 80 written, and 20 of the empty ones are a work area for the end of the year.", "160 TB allocated, 80 used, 20 annual scratch."),
    _department("old-project", "Old project", 31.5, "A project that ended years ago. Its server was thrown out, and nobody told the cabinet.",
                "A finished project: 40 TB handed out, and no server that could see them.", "40 TB allocated, unmasked."),
    _r("arrays", "storage", "The arrays, 10 TB a square", (46, 2, 28, 38), dict(
        novice="Cabinets full of drives, drawn as one hundred squares. Blue is kept so that a broken drive loses nothing. Yellow has something written on it. Orange was given away "
               "and is empty. Green can still be given to somebody.",
        standard="1,000 TB of disks in arrays of one or several makers, ten to a square. Blue: protection. Yellow: written. Orange: handed out and empty. Green: not handed out.",
        expert="1,000 TB raw. Blue RAID and spare, yellow used, orange allocated-unused, green free."), grid=[10, 10]),
    _r("program", "program", "Storage Resource Manager", (2, 44, 72, 12), dict(
        novice="The program this page is about. It asks both ends, joins the answers and writes reports. No data of the departments passes through it.",
        standard="Collectors for arrays, switches and servers, one database, and reports on top. It reads and reports, and leaves the storage as it is.",
        expert="SRM: collectors, back end, reports. Out of band.")),
    _r("servers-say", "answer", "What the servers say", (3.5, 47.5, 21, 7.5), dict(
        novice="The answers of the servers: how much of their disks is filled.",
        standard="How full each disk is, collected from the servers. This half can only be had there.",
        expert="Host-side used capacity."), parent="program"),
    _r("joined", "finding", "Put together", (30, 47.5, 12, 7.5), dict(
        novice="Here the two answers are laid side by side, volume by volume. The difference is space that was given away and is empty.",
        standard="Both answers for the same volume, joined into one line from the program that uses it down to the disk. The number is what was handed out and not filled.",
        expert="Host to LUN mapping: allocated minus used."), parent="program"),
    _r("arrays-say", "answer", "What the arrays say", (47.5, 47.5, 25, 7.5), dict(
        novice="The answers of the cabinets: how much they have given away, and to which server.",
        standard="The size of every volume, and which server may use it. An array sees reading and writing and does not see files.",
        expert="Array-side allocated capacity, masking, I/O."), parent="program"),
    _r("new-array", "purchase", "New array", (79, 2, 19, 11.5), dict(
        novice="A new cabinet that the company thinks it needs. It is on this page to show what a wrong number can cost.",
        standard="The purchase that depends on the number above. Drawn here, and no part of the product.",
        expert="Pending purchase, decision aid only.")),
    _r("take-back", "report", "List of quiet volumes", (79, 16.2, 19, 11.5), dict(
        novice="A list of volumes that nobody has read or written for a while, and of those that no server can see.",
        standard="A report on volumes without reading or writing and on volumes no server sees. How long quiet has to last is for the owner to set.",
        expert="Reclaim report: no-I/O and unmasked LUNs.")),
    _r("person", "person", "Person who decides", (79, 30.4, 19, 11.5), dict(
        novice="Someone who reads the list, asks the departments, and says yes or no. The program can't do this part.",
        standard="Whoever answers for the storage. No volume goes back without this yes.",
        expert="Storage owner sign-off.")),
    _r("bills", "report", "Bills", (79, 44.5, 19, 11.5), dict(
        novice="Every department gets a bill for the room it was given, whether it is full or empty.",
        standard="Size handed out times a price for the class of storage, worked out about once a day. Some companies only show the bill and collect no money.",
        expert="Chargeback or showback, per LUN capacity and service level.")),
]

ANATOMY = IdeaAnatomy(
    id="srm", name="Storage Resource Manager", tagline="A program that asks the storage and the servers about the same space, and compares",
    height=58, left_caption="Those who use the space", right_caption="What follows from it",
    kind_labels={"server": "servers", "department": "departments", "storage": "arrays", "program": "the program", "answer": "the two answers", "finding": "the difference",
                 "purchase": "a purchase", "report": "reports and bills", "person": "a person"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Large companies keep their data in cabinets of drives and hand out pieces to their departments. The cabinet knows how much it gave away and not what became of it. "
               "The department's computer knows how full its disk is and not what lies behind it. So space that was given away years ago stays empty, and nobody notices. This "
               "program asks both ends and compares. It finds the empty pieces, and it can send every department a bill. Whether an empty piece is still needed, only a person can say.",
        plain="A program that asks the storage how much it gave away and asks the computers how much they use. The difference is empty space nobody missed. It lists that space and "
              "sends out bills, and people decide what is taken back.",
        standard="Storage Resource Manager collects from arrays of several makers and from the servers that use them, and joins the answers volume by volume. In this example 700 TB "
                 "are handed out and 400 are written. The other 300 can partly be won back, through a list of quiet volumes and through bills. What is quiet and still needed is a "
                 "question for people.",
        technical="Joins array-side allocation with host-side use for multivendor block, file and object storage. Reclaim reports list LUNs without I/O and unmasked LUNs; chargeback "
                  "runs on LUN capacity by service level. On thin pools the unused part is a promise and takes no disk.",
        expert="Dell SRM 5.1: end-to-end capacity, reclaim, chargeback. Allocated against used is the product."),
    stats=[Stat(label="Asks", value="Arrays, switches and servers"), Stat(label="Makers", value="Dell and others"), Stat(label="Finds", value="Volumes nobody uses or sees"),
           Stat(label="Bills go by", value="Size handed out and class of storage"), Stat(label="Bills are worked out", value="About once a day"), Stat(label="In this example", value="300 of 700 TB empty")],
)
