"""Dell's shelf on the left, a hall without a cable on the right, and a table with a list and a suitcase between them.

One cell of the shelf is ten packages, one cell of the suitcase is one. No
picture of the program's screen was found that Dell shows in the open.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("shelf", "shelf", "Dell's shelf of update packages", (2, 2, 35, 39.5), dict(
        novice="Everything Dell offers for its servers, as small programs that each repair or improve one part. One square is ten packages. Yellow ones go into the suitcase, blue "
               "ones stay here because this hall has no use for them, and orange ones should have come along and didn't.",
        standard="Dell's catalog: the latest firmware, BIOS and drivers for all current servers, ten packages to a square. Yellow is packed, blue is left, orange is missing in the "
                 "hall. The number of 4,000 is made up.",
        expert="Enterprise catalog, 10 DUPs per cell. Yellow selected, blue not applicable, orange missed. Count illustrative."), grid=[20, 20]),
    _r("calendar", "calendar", "Two weeks, Monday first", (2, 44.5, 35, 11.5), dict(
        novice="Not a part of the program. It shows which day it is in the story, in blue. The yellow day is the one on which the suitcase was packed. Mondays matter, because that is when "
               "the shelf changes.",
        standard="Drawn here, not a part. Blue is today, yellow the day of packing, orange a Monday that has passed since. Dell renews its catalogs on Mondays.",
        expert="Story clock. Catalog refresh on Mondays."), grid=[7, 2]),
    _r("list", "list", "List of servers", (43, 2, 21, 17), dict(
        novice="What the program knows about the hall: one square for each server, with what is inside and how old its programs are. If a server is not on this list, the program "
               "can't pack for it.",
        standard="The inventory, one square to a server. It comes from Dell's own management tools, or from a file that somebody carried out of the hall. Orange squares are servers it lacks.",
        expert="Inventory source: OME, iDRAC, CMC, vCenter or SCCM plug-ins. Orange: nodes not inventoried."), grid=[11, 4]),
    _r("suitcase", "case", "The suitcase", (43, 24, 21, 32), dict(
        novice="What is carried through the door: a folder on a stick, or a disc from which a server can start. Here one square is one package. Yellow ones are needed. Orange ones are "
               "of no use here, or out of date.",
        standard="The finished collection, one package to a square, exported as a folder with its own catalog, as scripts, or as a disc that a server starts from. Orange is of no use here, or out of date.",
        expert="Exported repository: share, SUU, deployment pack or bootable ISO. One DUP per cell."), grid=[6, 12]),
    _r("door", "door", "Door", (69, 24, 6, 20), dict(
        novice="The only way into the hall. Somebody has to ask for a date, show a badge and carry the suitcase through.",
        standard="The way in, on foot. Between packing and the date for the door lie days, and sometimes a Monday.",
        expert="The air gap.")),
    _r("hall", "hall", "Hall, no line outside", (79, 2, 19, 54), dict(
        novice="A room full of servers with no cable to the outside. It might belong to a power station, a factory or an army. Nothing can break in through a wire, and nothing useful "
               "comes in through one either.",
        standard="A server room cut off from the internet on purpose.",
        expert="Air-gapped site.")),
    _r("servers", "servers", "Servers", (80.5, 6, 16, 20), dict(
        novice="The servers standing in the hall, one square for each. Orange squares are ones that nobody has written on the list.",
        standard="What really stands in the hall, one square to a server. It may be more than the list says.",
        expert="Installed base, one node per cell."), parent="hall", grid=[6, 8]),
    _r("station", "station", "Where updates are installed", (80.5, 29, 16, 11), dict(
        novice="A computer in the hall on which the suitcase is opened. From here the packages go to the servers.",
        standard="The computer or the starting disc that puts the packages on the servers. The number says how many of them are current.",
        expert="Local repository target: iDRAC, LC or OME inside the enclave.")
       , parent="hall"),
    _r("extra", "extra", "Power supply firmware", (80.5, 43, 16, 11.5), dict(
        novice="Something the suitcase never holds. New programs for the power supplies, and for one kind of small control chip, are not on this shelf. They have to be thought of apart.",
        standard="Firmware for power supplies and for the control chips called CPLD is not in the catalog, because it needs the power to be cut. It has to be fetched apart.",
        expert="PSU and CPLD firmware: not in the DRM catalog, hard power cycle needed."), parent="hall"),
]

ANATOMY = IdeaAnatomy(
    id="repository-manager", name="Dell Repository Manager", tagline="A program that packs updates for servers with no line to the internet",
    height=58, left_caption="Outside, on the internet", right_caption="Inside, behind the door",
    kind_labels={"shelf": "Dell's packages", "calendar": "the date, not a part", "list": "what is known of the hall", "case": "what is carried", "door": "the way in",
                 "hall": "the hall", "servers": "servers", "station": "where it is unpacked", "extra": "never in the suitcase"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Servers need repairs now and then, in the form of small programs called update packages. Most fetch them from the internet. Some servers are kept away from it on purpose, "
               "and somebody has to carry the packages in. Dell Repository Manager is a free program that packs for them. You give it a list of your servers, and out of thousands "
               "of packages it takes the few dozen that fit and are newer. There are two ways for it to be wrong. The list can be out of date, and so can the suitcase, because Dell "
               "changes its shelf every Monday.",
        plain="A program that packs updates for servers with no internet. It compares a list of your servers with everything Dell offers and takes only what fits. The result is right on "
              "the day it is packed. Dell changes its shelf every Monday.",
        standard="Dell Repository Manager builds collections of update packages. It holds the inventory of your servers against Dell's catalog, picks what fits and is newer, and writes a "
                 "folder, scripts or a disc that a server can start from. That is how servers without a line to the outside get firmware. The result is as good as the inventory, and "
                 "as fresh as the last Monday before it was packed.",
        technical="Builds custom repositories of Dell Update Packages from inventory or by hand, with versions and scheduled refresh. Exports catalogs, SUU, deployment scripts and "
                  "bootable ISOs. Catalogs refresh weekly on Mondays; CPLD and PSU firmware excluded.",
        expert="DRM 3.5.x: applicable-DUP repositories for air-gapped fleets. Failure modes: inventory drift and catalog age."),
    stats=[Stat(label="License", value="none needed"), Stat(label="Dell's catalogs change", value="every Monday"), Stat(label="Latest version named", value="3.5.3"),
           Stat(label="What comes out", value="catalog, scripts, or a starting disc"), Stat(label="Reads servers from", value="OpenManage Enterprise, iDRAC and others"),
           Stat(label="Not in the catalog", value="power supply and CPLD firmware")],
)
