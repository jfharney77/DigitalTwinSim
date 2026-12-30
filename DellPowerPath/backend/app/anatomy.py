"""A server, two switches and a storage array, with the four paths between them drawn as lanes.

Dell's drawing of the parts that can fail is shown beside it. Its outlines were
measured on Dell's page on 2026-12-29.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_LANE = (13, 21, 30, 38)
_COUNT = dict(
    novice="PowerPath's memory of this path: how often it has let a request down. \"1 in 100\" means that one request in a hundred failed. A lower second number is worse.",
    standard="Requests that get through on this path for each one that fails. PowerPath compares the figure with the limit.",
    expert="I/Os per failure on this path, tested against the iopf limit.")
_CARD = dict(
    novice="A plug-in card with the socket for the storage cables. There are two, so that one can break.",
    standard="One of two adapter cards. Each carries two of the four paths.",
    expert="HBA or NIC; two paths each.")
_SWITCH = dict(
    novice="A box that joins many servers to many storage machines. There are two and they are not connected to each other, so a fault in one can't spread.",
    standard="One of two switches, kept apart from each other. Each carries two paths.",
    expert="Fabric A or B; two paths each.")
_CABLE = dict(
    novice="The cable that belongs to this path alone. The number is how many requests go over it each second. Green has never failed, yellow fails within the limit, orange fails too often, and grey is "
           "plugged in and not used.",
    standard="The cable between switch and storage that only this path uses, with the requests it carries each second. Cables, plugs and optics wear out slowly, and this is where the fault sits.",
    expert="Switch-to-array link of this path, with its IOPS.")
_PORT = dict(
    novice="A socket on the storage machine where this path ends.",
    standard="The storage port where this path ends. If many servers bench paths to the same port, the port is the likely culprit.",
    expert="Target port of this path.")

REGIONS = [
    _r("server", "server", "Server", (1, 1, 46, 54), dict(
        novice="The computer that runs the booking program. PowerPath is installed here too. Dell's drawing calls it the host.",
        standard="The machine that asks for the data. Program, PowerPath and both cards are inside it.",
        expert="The host.")),
    _r("program", "application", "Booking program", (3, 13, 11, 32), dict(
        novice="The program the people at the desks use. It knows nothing about paths. It asks for data and waits.",
        standard="The application. It sees one disk and has no idea that there are four ways to it.",
        expert="Application; sees one pseudo device."), parent="server"),
    _r("powerpath", "controller", "PowerPath, picks a path for each request", (3, 4.6, 42, 6), dict(
        novice="A program that stands between the booking program and the cables. It deals out the requests, keeps count of failures, and decides which paths to use.",
        standard="Dell's multipathing software. It sends each request down the least burdened path and keeps the four counts below.",
        expert="PowerPath: load balancing, failover, autostandby."), parent="server"),
    *[_r(f"count-{i + 1}", "monitor", f"Path {i + 1} fails", (18, _LANE[i], 13, 7), _COUNT, parent="server") for i in range(4)],
    _r("card-1", "nic", "Card 1", (36, 13, 9, 15), _CARD, parent="server"),
    _r("card-2", "nic", "Card 2", (36, 30, 9, 15), _CARD, parent="server"),
    _r("sent-again", "ledger", "Failed, sent again each second", (3, 46.8, 42, 7.4), dict(
        novice="A count drawn for this page, not a part. It is the number of requests in each second that failed and had to be asked a second time.",
        standard="Drawn here, not a part: requests per second that failed and had to go again by another path.",
        expert="Retries per second. A readout, not a component."), parent="server"),
    _r("switch-1", "switch", "Switch 1", (52, 13, 9, 15), _SWITCH),
    _r("switch-2", "switch", "Switch 2", (52, 30, 9, 15), _SWITCH),
    *[_r(f"cable-{i + 1}", "cable", f"Cable {i + 1}", (66, _LANE[i], 11, 7), _CABLE) for i in range(4)],
    _r("limit", "config", "Limit: a path may fail", (52, 2, 25, 8), dict(
        novice="The rule. A path that fails more often than this is not used any more. The figure of one in a thousand is from a sample screen of Dell's.",
        standard="A setting of PowerPath's: the fewest requests per failure a path must manage. 1,000 is on a sample screen of Dell's, and whether it is the figure PowerPath ships with was not found.",
        expert="iopf limit. 1000 per Dell's sample output; shipped default not confirmed.")),
    _r("bench", "queue", "The bench: paths set aside", (52, 48, 25, 7), dict(
        novice="A list drawn for this page, not a part. A path on the bench is still plugged in, and PowerPath sends nothing down it. After a day it gets another chance. If all the "
               "others broke, it would be used at once.",
        standard="Drawn here, not a part: the paths PowerPath has set aside. They stay connected, get another try after a day, and are used sooner if every other path is dead.",
        expert="Paths in asb:iopf. Aging period 1 d; last-resort use if all active paths die.")),
    _r("array", "array", "Storage array", (82, 1, 17, 54), dict(
        novice="The machine full of drives that holds the files of many servers.",
        standard="The storage machine. A PowerMax can also collect what each server has benched, so that one bad port shows up as many servers' complaint.",
        expert="Array. PowerMax receives flaky-path reports from hosts.")),
    *[_r(f"port-{i + 1}", "ports", f"Port {i + 1}", (84, _LANE[i], 5.5, 7), _PORT, parent="array") for i in range(4)],
    _r("volume", "store", "The data", (91.5, 13, 6, 32), dict(
        novice="The files themselves. All four paths end at the same files, so it doesn't matter which path brings the answer.",
        standard="One disk volume, reachable through every port.",
        expert="The LUN, presented on all four ports."), parent="array"),
]

_FRAME = (423, 243, 1018, 571)
LIVE_PICTURES = [
    LivePicture(
        id="failure-points", label="Dell's drawing of the paths",
        image_url="https://dl.dell.com/content/guides/public/Html/pp_product_guide_8x/images/GUID-E0E72D97-2113-426B-B5B5-6770F4AF8477-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/automatic-path-failover?guid=guid-677cbfad-b93e-45ad-b791-9e5fd0a2afc5&lang=en-us",
        page_label="Automatic path failover, Dell PowerPath for Linux Product Guide",
        width=595, height=328, front="left", credit="Dell Technologies, shown from dell.com",
        caption="Dell's drawing of the points where a path can fail: two cards in the host, two switches, and four ports on the storage system.",
        hotspots=[outline("server", (423, 372, 523, 486), _FRAME, None, "Host"),
                  outline("card-1", (431, 410, 515, 438), _FRAME, None, "HBA/NIC 1"), outline("card-2", (431, 443, 515, 471), _FRAME, None, "HBA/NIC 2"),
                  outline("switch-1", (589, 328, 704, 437), _FRAME, None, "Switch"), outline("switch-2", (593, 445, 708, 554), _FRAME, None, "Switch"),
                  outline("array", (782, 284, 1018, 540), _FRAME, None, "Storage system"),
                  *[outline(f"port-{i + 1}", (806, y, 878, y + 28), _FRAME, None, "Interface port") for i, y in enumerate((355, 388, 465, 498))]]),
]
#: When the picture was last looked at.
PICTURES_SEEN = "2026-12-29"

ANATOMY = IdeaAnatomy(
    id="powerpath", name="PowerPath", tagline="Software on a server that chooses a path to the storage for every request",
    height=56, left_caption="The server that asks", right_caption="The storage that answers",
    kind_labels={"server": "server", "application": "program", "controller": "PowerPath", "monitor": "PowerPath's count for a path", "nic": "cards", "ledger": "a count, not a part",
                 "switch": "switches", "cable": "one path's own cable", "config": "a setting", "queue": "a list, not a part", "array": "storage", "ports": "storage ports", "store": "the data"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="Imagine a town with four roads to the hospital. If one is closed, there is a sign, and everyone takes the other three. Now imagine a road that is open but loses one car in a hundred. "
               "There is no sign, so a quarter of the cars keep taking it. A server and its storage are joined by such roads, and a worn cable behaves just like that. PowerPath is a "
               "program that counts the losses on each road and stops using one that loses too many.",
        plain="A server reaches its storage by four paths. When one is cut, the others take over. A path that fails now and then is worse, because it still gets its share of the work. PowerPath counts the "
              "failures and stops using such a path.",
        standard="PowerPath is Dell's multipathing software: it spreads a server's storage requests over every path and moves them when a path fails. This page is about the path that only half "
                 "fails. One request in 100 lost on one of four paths means 90 second tries every second, and nothing reports it. PowerPath compares each path's requests per "
                 "failure with a limit and benches the ones below it.",
        technical="Multipathing with an I/Os-per-failure check. A path under the limit goes into autostandby, stays connected without traffic, and is reset after an ageing period of one day by default.",
        expert="asb:iopf in one picture: 1% errors on one of four paths, limit 1000, aging 1 d."),
    stats=[Stat(label="Kind of product", value="software, installed on the server"), Stat(label="Works with", value="PowerMax, VMAX, PowerStore, Unity XT"),
           Stat(label="Limit in Dell's sample", value="1,000 requests per failure"), Stat(label="Another chance after", value="1 day, the default"),
           Stat(label="Used here", value="4 paths, 36,000 requests a second"), Stat(label="Price", value="by quote, with a trial")],
)
