"""Two firms, two doors with a list at each, and one tree of folders with a wall through it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("first-firm", "people", "First firm", (2, 2, 20, 25), dict(
        novice="600 people, one square for ten of them. Green people reach their own files and no others. Orange ones can open somebody else's.",
        standard="600 people, one square for ten. Green reaches its own files only, orange can open a stranger's.",
        expert="Tenant one, 600 users. Orange: cross-exposed."), grid=[10, 6]),
    _r("second-firm", "people", "Second firm", (2, 32.5, 20, 19.5), dict(
        novice="400 people of the firm that was bought, one square for ten of them. Grey people can't get in.",
        standard="400 people, one square for ten. Grey has no way in, green and orange as above.",
        expert="Tenant two, 400 users. Grey: no access."), grid=[10, 4]),
    _r("first-door", "way-in", "First door and its list", (28, 2, 18, 25), dict(
        novice="The way in for the first firm. It has its own network address. A list hangs beside it, and in this list number 1001 is the bookkeeper.",
        standard="The first zone's way in: its own addresses and its own directory of people. In this list 1001 is the bookkeeper.",
        expert="Zone one: IP pool and authentication providers.")),
    _r("second-door", "way-in", "Second door and its list", (28, 32.5, 18, 19.5), dict(
        novice="The way in for the second firm, once it has a zone of its own. In the list that hangs here number 1001 is a truck driver.",
        standard="The second zone's way in, with its own addresses and directory. In this list 1001 is a truck driver.",
        expert="Zone two: its own pool and providers.")),
    _r("first-folders", "folders", "First firm's folders", (52, 2, 18.5, 25), dict(
        novice="The part of the tree with the first firm's files. A file doesn't carry its owner's name. It carries a number.",
        standard="The first firm's part of the tree. Each file carries the number of its owner and no name.",
        expert="Base path of zone one. Ownership stored as UID.")),
    _r("zone-wall", "divider", "The wall", (52, 28.2, 18.5, 3.1), dict(
        novice="Not a thing you can touch. It is the rule that somebody who came in by one door sees only one part of the tree. Green means it holds, orange that a folder lies across it, and grey "
               "that there is none.",
        standard="A rule and not a part: a zone shows only the folders below its own starting point. Green holds, orange has a folder across it, grey isn't there.",
        expert="Zone isolation by base path. Green intact, orange overlapped, grey absent.")),
    _r("second-folders", "folders", "Second firm's folders", (52, 32.5, 18.5, 19.5), dict(
        novice="The part of the tree with the second firm's files. These carry numbers too, and some are the same numbers as above.",
        standard="The second firm's part of the same tree. Its files carry numbers as well, 50 of them the same as above.",
        expert="Base path of zone two. 50 UIDs coincide with zone one.")),
    _r("system-zone", "system", "System zone", (78, 2, 20, 12), dict(
        novice="A small third door for the people who run the storage. It sees everything, so Dell advises using it for that work only and keeping files out of it.",
        standard="The zone every cluster has from the start. It can see all the others, so Dell advises keeping it for administration and not for files.",
        expert="System zone: administration only, as recommended.")),
    _r("shared-folder", "folders", "A folder both want", (78, 18, 20, 24), dict(
        novice="10 terabytes of drawings that both firms need. One square is one copy. An orange one lies across the wall, in both zones. Two green ones are a copy for each side.",
        standard="10 TB that both firms want, one square for each copy. Orange lies across both zones, green is a copy inside one.",
        expert="Shared dataset, 10 TB: overlapping (orange) or duplicated (green)."), grid=[2, 1]),
    _r("on-the-disk", "disk", "Written on the disk", (78, 45, 20, 7), dict(
        novice="What is really written beside a file as its owner. Here it is the number 1001 and nothing else, whichever firm the person works for. People known only to a Windows directory are written "
               "down differently, with an identity that nobody shares.",
        standard="The owner as stored with a file. For people with a real number, as from a UNIX list, it is that number. For people known only to Active Directory it is a Windows identity, which is unique.",
        expert="On-disk identity, native mode: real UID if there is one, otherwise SID.")),
]

ANATOMY = IdeaAnatomy(
    id="access-zones", name="PowerScale access zones", tagline="Walls through one storage cluster, each side with its own list of people",
    height=54, left_caption="People", right_caption="Files",
    kind_labels={"people": "people, one square for ten", "way-in": "ways in", "folders": "folders", "divider": "a rule, not a part", "system": "administration", "disk": "what is stored"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A PowerScale is a large storage system for files, with one tree of folders for everybody. Beside each file it writes down who owns it. For many people it writes a number and not a name. "
               "If two firms share the system, the same number can belong to two people who have never met, and each of them can open the other's files. An access zone prevents this. It gives each "
               "firm its own way in, its own list of people and its own part of the tree. The numbers stay as they are.",
        plain="Two firms can share one PowerScale without seeing each other's files, even if both have an employee number 1001. Each gets a zone with its own list of people and its own folders. A folder "
              "that lies in both zones brings the danger back.",
        standard="An access zone gives a group of people its own way into a PowerScale cluster, its own directory to look them up in and its own part of the folder tree. Files often carry only the owner's "
                 "number, so two lists with the same numbers would open strangers' files to each other. In separate zones the two lists never meet. Where zones overlap, they do.",
        technical="A zone binds authentication providers, addresses and a base path. Colliding UIDs are harmless while base paths are disjoint. Overlapping zones with different providers need SIDs as "
                  "on-disk identity. One AD domain per zone; 50 zones, 500 for NFS only from OneFS 9.16.",
        expert="Per-zone providers and disjoint base paths neutralize UID collisions. An overlap brings them back unless SIDs are stored."),
    stats=[Stat(label="What a zone has", value="its own addresses, list of people and folders"), Stat(label="Zones on a cluster", value="up to 50"),
           Stat(label="With NFS only", value="up to 500, from OneFS 9.16"), Stat(label="Windows domains in a zone", value="one"), Stat(label="System zone", value="for administration, not for files"),
           Stat(label="Overlap", value="possible, only for data that must be shared")],
)
