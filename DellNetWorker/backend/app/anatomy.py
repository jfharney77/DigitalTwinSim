"""Twenty servers at the bottom, the store at the top, and two roads between them.

One square of the servers is one server; one square of the store is one
terabyte. Outlines were traced by eye on Dell's drawing on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS, SERVERS, TOTAL_TB
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("store", "store", "The store, one square for each TB", (2, 2, 96, 14), dict(
        novice="The machine that keeps the copies. It never keeps the same piece twice. Green is what it already had, yellow came straight from a server tonight, and blue came through the middle.",
        standard="A PowerProtect Data Domain. Green squares are data it already held, yellow ones came straight from the servers tonight and blue ones came through the node.",
        expert="Data Domain, DD Boost devices. Green deduplicated, yellow Client Direct, blue via the node."), grid=[TOTAL_TB, 1]),
    _r("director", "server", "NetWorker server", (2, 23, 13.5, 13), dict(
        novice="The machine that gives the orders. It knows what has to be saved and when, and it keeps the list of what was saved. Without the list nobody would find anything again.",
        standard="Runs the schedule, keeps the index of every backup and writes the log. No backup data goes through it here.",
        expert="NetWorker server: nsrd, client file index, media database, daemon.raw.")),
    _r("node", "node", "Storage node", (20, 23, 29, 13), dict(
        novice="The machine in the middle. All data used to go through it. It still has the keys to the store: it manages the places there that the servers write to.",
        standard="Manages the devices on the store. In the old way it also carries the data, here at 2 TB an hour. With Client Direct it carries none.",
        expert="NetWorker storage node. Device control always; data path only on fallback. 2 TB/h is illustrative.")),
    _r("sieve", "sieve", "A sieve in each server", (53, 23, 27, 13), dict(
        novice="A small program that runs in every one of the twenty servers. It is drawn once here. It asks the store what it already has and holds that back, so that only new pieces go out.",
        standard="The part of NetWorker on each server that finds out which pieces the store has and sends only the others. It is one block here and runs twenty times. It uses the servers' own processors.",
        expert="DD Boost library on each client: source-side deduplication. Drawn once, runs on 20 hosts.")),
    _r("bare", "count", "Not protected", (84.5, 23, 13.5, 13), dict(
        novice="Not a machine. It counts the terabytes that have no copy from tonight. It should always be zero in the morning.",
        standard="Drawn here, not a part: how much of the 40 TB has no copy from tonight.", expert="TB outside tonight's recovery point. A count."), gauge="up"),
    _r("servers", "client", "Twenty servers with 2 TB each", (2, 43, 96, 14), dict(
        novice="The company's servers, one square for each. Yellow ones send straight to the store, blue ones have to go through the middle, and orange ones got no copy tonight.",
        standard="The twenty machines to protect, 40 TB in all. Yellow sends straight, blue goes through the node, orange has no copy from tonight.",
        expert="20 clients, 2 TB each. Yellow Client Direct, blue traditional, orange unprotected."), grid=[SERVERS, 1]),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_F = (106, 0, 1335, 813)

LIVE_PICTURES = [
    LivePicture(
        id="two-roads", label="Dell's drawing of both roads",
        image_url="https://dl.dell.com/content/guides/public/Html/networker_datadomainboost_integration_guide_19.10/images/GUID-73B1081C-AC34-40FC-9F77-DC71BA203F7A-low.png",
        page_url="https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us",
        page_label="Client Direct deduplication environment, Dell NetWorker and Data Domain Boost 19.10 Integration Guide",
        width=1656, height=1095, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="How Dell draws it. The red dashed lines are data that was sifted before it was sent. The blue line is a machine that sends everything to the storage node, the old way.",
        hotspots=[outline("store", (302, 140, 535, 224), _F, None, "Data Domain system"),
                  outline("node", (443, 592, 530, 717), _F, None, "Storage node"),
                  outline("director", (164, 592, 252, 717), _F, None, "NetWorker server"),
                  outline("servers", (855, 0, 943, 124), _F, None, None, "One of three client machines in the drawing. This one sends its files straight to the store.")]),
]

ANATOMY = IdeaAnatomy(
    id="networker", name="NetWorker", tagline="Backup software in which each server sends its own new data straight to the store",
    height=59, left_caption="Left road: through the middle", right_caption="Right road: straight to the store",
    kind_labels={"store": "the store", "server": "the machine that gives orders", "node": "the machine in the middle", "sieve": "a program in each server", "count": "a count, not a part",
                 "client": "the servers to protect"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="NetWorker is a program that copies a company's data to a safe place every night. The old way was to send everything through one machine in the middle, and with many servers that takes longer than "
               "a night. NetWorker can also let each server send its data straight to the store, and only the pieces that the store doesn't have. Then the machine in the middle carries nothing at all. "
               "It would be easy to think that it can go. But it still looks after the places in the store where the data is put, and without it no backup starts.",
        plain="A backup program. Each server sends only its new data, straight to the place where copies are kept. The machine in the middle no longer carries data, but it still manages the store, so it has to stay on.",
        standard="NetWorker backs up servers to a store such as a Data Domain. With Client Direct, which is on by default, each server drops what the store already has and sends the rest straight there. The "
                 "storage node in the middle carries no data. It still manages the devices on the store, and a server that can't reach the store falls back to it.",
        technical="NetWorker with DD Boost and Client Direct: source-side deduplication, data path client to Data Domain, control path through the storage node. Automatic fallback when ports 111, 2049, 2051 "
                  "or 2052 are closed.",
        expert="Client Direct removes the storage node from the data path, not from the control path."),
    stats=[Stat(label="Kind of product", value="backup software"), Stat(label="Sending straight", value="on by default"), Stat(label="Version seen on sale", value="19.14"),
           Stat(label="In this story", value="20 servers, 40 TB"), Stat(label="Sent on a usual night", value="2 TB of 40"), Stat(label="Dell's own claim", value="up to 98% less traffic")],
)
