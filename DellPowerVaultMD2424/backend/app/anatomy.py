"""Two servers with one shelf of drives between them, and the two cables that belong to one of them.

Outlines were traced by eye on Dell's cabling drawing on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_MODULE = dict(novice="One of two small modules that the cables plug into. It passes on what the drives say and looks after fans and lights. Both have to be cabled to the same server.",
               standard="One of two management modules, which Dell calls EMMs. Both must be connected to the one server, so there are always two cables.",
               expert="EMM, SAS expander. Redundant-path cabling only; both to one host.")
_PSU = dict(novice="One of the shelf's two power supplies. The shelf has power of its own, so its drives go on turning when the server is dead.",
            standard="One of the shelf's two supplies. They don't depend on the server.", expert="Shelf PSU, 1+1, independent of the host.")

REGIONS = [
    _r("first-server", "server", "The first server", (2, 2, 27, 41), dict(
        novice="The server that owns the shelf. Everything the shelf holds is reached through this one machine.",
        standard="The one server the shelf is attached to. Dell allows no second.", expert="The single attached host.")),
    _r("first-board", "board", "Mainboard", (3.5, 6, 10.5, 15), dict(
        novice="The large circuit board that holds the server's processor. When it fails, everything else in the server is fine and useless.",
        standard="The server's mainboard. It is the part that fails in this story.", expert="System board; the failed part."), parent="first-server"),
    _r("first-card", "card", "RAID card", (16.5, 6, 11, 19), dict(
        novice="The card that does the thinking for the shelf. It spreads the data over the drives so that one of them may break, and it knows where everything is.",
        standard="A PERC H965e, or an H840 in older servers. It holds the plan of how the data lies on the shelf's 24 drives, and a copy of that plan is on the drives.",
        expert="PERC H965e or H840. Config on the card and, as metadata, on the disks."), parent="first-server"),
    _r("first-drives", "drive", "Own drives", (3.5, 23, 10.5, 18.5), dict(
        novice="Drives inside the server itself, with 20 terabytes on them. No cable can take them to another machine.",
        standard="The server's own drives, 20 TB in this story. They come back only when the server does.", expert="Internal drives, 20 TB. Captive to this chassis."), parent="first-server", grid=[2, 4]),
    _r("first-memory", "card", "Memory on the card", (16.5, 27, 11, 14.5), dict(
        novice="A little memory on the card itself. What a program saves lands here for a moment before it goes to the drives. Dell says it is kept even without power, but it is kept on this card, in this server.",
        standard="The card's own memory, where writes wait before they go to the drives. Dell's guide for the H840 says that it survives a power cut and is written out when the server starts again.",
        expert="Non-volatile write cache on the PERC. Preserved on the card, not on the shelf."), parent="first-server"),
    _r("shelf", "shelf", "The MD2424 shelf", (36, 2, 28, 53), dict(
        novice="The product on this page: a flat box of 24 drives. It gives one server more room, and it can't do anything without that server.",
        standard="The PowerVault MD2424: 2U, 24 drives, no controller. It is attached to one server at a time.", expert="MD2424 JBOD, 2U24, single host.")),
    _r("module-1", "module", "Module 1", (37.5, 6, 25, 8.5), _MODULE, parent="shelf"),
    _r("module-2", "module", "Module 2", (37.5, 16.5, 25, 8.5), _MODULE, parent="shelf"),
    _r("shelf-drives", "drive", "24 drives", (37.5, 27.5, 25, 17), dict(
        novice="The 24 drives. Green means that somebody can read them. Blue means that they are whole and nobody can. Yellow means that a card has found them and won't use them before it is told to.",
        standard="24 drives of 2.5 inches. Green is in reach, blue is whole and out of reach, yellow is foreign: found by a card that didn't set them up.",
        expert="24 × 2.5-inch SAS. Green online, blue orphaned, yellow foreign."), parent="shelf", grid=[12, 2]),
    _r("psu-1", "power", "Supply 1", (37.5, 46.5, 11.5, 7), _PSU, parent="shelf"),
    _r("psu-2", "power", "Supply 2", (51, 46.5, 11.5, 7), _PSU, parent="shelf"),
    _r("spare-server", "server", "The spare beside it", (71, 2, 27, 41), dict(
        novice="A second server that is ready to be used. Until somebody moves the cables, it can't see the shelf at all, even though it stands right beside it.",
        standard="A spare server with the same kind of card and nothing connected.", expert="Cold spare host with a matching PERC.")),
    _r("spare-card", "card", "RAID card", (72.5, 6, 11, 19), dict(
        novice="A card of the same kind, with nothing to do. It can take over drives that another card set up, once a person says so.",
        standard="A RAID card of the same kind as the first. It finds the drives as foreign and can import them.", expert="PERC of the same generation; imports foreign configurations."), parent="spare-server"),
    _r("spare-board", "board", "Mainboard", (86, 6, 10.5, 15), dict(
        novice="The circuit board of the spare server. Nothing is wrong with it.", standard="The spare's mainboard, running and idle.", expert="Spare host's system board."), parent="spare-server"),
    _r("spare-drives", "drive", "Own drives", (86, 23, 10.5, 18.5), dict(
        novice="The spare's own drives. They hold its programs and none of the 200 terabytes.", standard="The spare's own drives, with its system on them and none of the data counted here.",
        expert="Spare's boot and local drives; not in the ledger."), parent="spare-server", grid=[2, 4]),
    _r("spare-memory", "card", "Memory on the card", (72.5, 27, 11, 14.5), dict(
        novice="The same small memory as on the first card. It is empty, and it knows nothing of what the first one still held.",
        standard="The spare card's own memory. It has no copy of what the first card held at noon.", expert="Spare PERC's cache. No mirroring between the two cards."), parent="spare-server"),
    _r("reach", "count", "Data somebody can read", (2, 46, 27, 9), dict(
        novice="Not a part. It shows how many of the 200 terabytes can be read at this moment.", standard="Drawn here, not a part: how much of the 200 TB is in reach.", expert="Online TB. A count, not hardware."),
       gauge="right"),
    _r("wait", "count", "The shelf's data was away for", (71, 46, 27, 9), dict(
        novice="Not a part. It is a clock that runs from the failure until the shelf can be read again. Most of that time a person is walking, looking and plugging.",
        standard="Drawn here, not a part: the time from the failure until the shelf is back. The times are this story's own.", expert="Time to recover the shelf; illustrative.")),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_F = (61, 0, 1379, 813)

LIVE_PICTURES = [
    LivePicture(
        id="cabling", label="How the cables run",
        image_url="https://dl.dell.com/content/guides/public/Html/md2412_md2424_om/images/GUID-4AF63A41-577C-473F-8F18-DD657FBB86AA-low.png",
        page_url="https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/connect-sas-cables?guid=guid-62b2dfc4-2213-49fc-9550-3df27b38475e&lang=en-us",
        page_label="Connect SAS cables, Dell PowerVault MD2412 and MD2424 Owner's Manual",
        width=2014, height=1242, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="Dell's drawing of a PERC H965e with the most it can take: eight shelves seen from behind, in two chains of four. This twin uses one shelf, the first at the top left.",
        hotspots=[outline("first-card", (336, 33, 1085, 150), _F, None, "H965e PERC", "The card alone. Dell doesn't draw the server around it."),
                  outline("shelf", (83, 259, 680, 367), _F),
                  outline("module-1", (182, 261, 377, 364), _F, None, "EMM"), outline("module-2", (381, 261, 576, 364), _F, None, "EMM"),
                  outline("psu-1", (116, 261, 174, 364), _F), outline("psu-2", (584, 261, 642, 364), _F)]),
]

ANATOMY = IdeaAnatomy(
    id="md2424", name="PowerVault MD2424", tagline="A shelf of 24 drives for one server",
    height=57, left_caption="The server in use", right_caption="The spare",
    kind_labels={"server": "servers", "board": "mainboards", "card": "RAID card and its memory", "drive": "drives", "shelf": "the shelf", "module": "management modules", "power": "power supplies",
                 "count": "counts, not parts"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a box of 24 drives that you put beside a server when the server is full. There is nothing clever in it. A card in the server decides how the data is spread over the drives, so the box "
               "belongs to that one server. If the server breaks, all the data is still there and nobody can read it. Then somebody has to come, move two cables to another server and tell it to take the "
               "drives over. Nothing has to be copied. But everybody waits until that person is done.",
        plain="A box of 24 drives for one server. If that server breaks, the data is safe and can't be read. Moving two cables to a spare server with the right card brings it back.",
        standard="The PowerVault MD2424 is a 2U shelf with 24 drives, two modules, two supplies and no controller. The RAID card in the server does the thinking, and Dell allows one server to a shelf. When that "
                 "server fails, nothing is lost and nothing can be read. A spare with the same kind of card gets the data back by moving two cables and importing the drives.",
        technical="2U24 SAS JBOD, two EMMs, single host, PERC H965e, H840 or an HBA. Host failure: recable both EMMs to a host with a PERC of the same generation, then import the foreign configuration.",
        expert="Single-host JBOD. RTO is a technician, two cables and a foreign import; RPO hinges on the PERC's preserved cache."),
    stats=[Stat(label="Drives", value="24 of 2.5 inches"), Stat(label="Controllers of its own", value="none"), Stat(label="Servers it can serve", value="one"), Stat(label="Cables to the server", value="2, one to each module"),
           Stat(label="Shelves on one RAID card", value="up to 8 on a PERC H965e"), Stat(label="Price", value="from $11,399.01"), Stat(label="Height", value="2U")],
)
