"""The server room, the cupboard and its list, and the way of a part between them.

Green is a part that fits, blue is what the list says and what Dell sends, orange
is a part and a server that no longer match or a gap that nobody knew of. The
drawing is made up for this twin; Dell's data sheet shows no such room.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("servers", "server", "The server room", (2, 2, 20, 41), dict(
        novice="The firm's servers, drawn as twenty squares. Each square stands for a twentieth of them. A yellow one is of the kind the cupboard was stocked for. An orange one is down, or is "
               "a newer kind that the cupboard has nothing for.",
        standard="The servers the spares are for, a twentieth of them to a square. Yellow ones are the kind on the list. Orange ones are down, or have been replaced by a kind that is not.",
        expert="Installed base, 5% per cell. Orange: failed, or outside the stocked models."), grid=[4, 5]),
    _r("cupboard", "cupboard", "The cupboard", (31, 2, 24, 26), dict(
        novice="The spare parts, in the firm's own building. It can be a cupboard, a shelf or a trolley. Green is a part that fits a server in the room. Orange is a part that fits nothing "
               "any more. A dark compartment is empty.",
        standard="The parts on site. Dell lets the customer choose the place, so it needn't be a cupboard. Green fits a server in the room, orange fits none, dark is empty.",
        expert="On-site depot. Green: usable. Orange: obsolete. Dark: stock-out."), grid=[5, 4]),
    _r("scanner", "scanner", "Scanner", (60, 9, 9, 12), dict(
        novice="A hand scanner, held to the label on a part each time one is taken out or put in. Nothing else tells the list what has happened in the cupboard.",
        standard="The only link between the parts and the list. A part is scanned out when it is used and in when it arrives.", expert="Scan-out and scan-in. The sole inventory event source.")),
    _r("screen", "inventory", "The list on the web page", (74, 2, 24, 26), dict(
        novice="A page on the web that shows what is in the cupboard. It shows what was scanned. If somebody forgot, the page goes on showing a part that is gone.",
        standard="Dell's online application, with the same 20 compartments. Blue is a part that the list says is there, whether it is or not.",
        expert="LOIS cloud inventory: book stock, as opposed to physical stock."), grid=[5, 4]),
    _r("van", "van", "Dell's van", (31, 34, 24, 9), dict(
        novice="It brings the parts that aren't in the building. Without the cupboard, a server stands still until the van is there. With it, the van mostly refills the cupboard.",
        standard="Delivery of parts. Whether it drives to the server or to the cupboard is the whole difference. In this story it takes four hours.",
        expert="Inbound parts: break-fix dispatch, or depot replenishment.")),
    _r("depot", "depot", "Dell's parts store", (74, 34, 24, 9), dict(
        novice="Where Dell keeps its parts. When the list shows an empty compartment, another part is sent from here without anybody asking.",
        standard="Dell's own stock. A part that is scanned out on site sets off a new one from here.", expert="Upstream stock. Auto-replenishes on scan-out.")),
    _r("faults", "ledger", "The 20 faults of the year", (2, 47, 53, 11), dict(
        novice="Not a thing in the room. One square for each fault. Green: the part was on the shelf. Blue: it was never kept there and came by van. Orange: it should have been there, "
               "and the compartment was empty.",
        standard="Drawn here, not a part of the service. Green faults were mended from the shelf, blue ones waited for a part that is not stocked, orange ones met a gap nobody knew of.",
        expert="Fault tally: hit, not stocked, stock-out."), grid=[20, 1]),
    _r("hours", "ledger", "Waiting and fitting in the year", (60, 47, 38, 11), dict(
        novice="The hours that servers stood waiting or were being mended, added up over the year. The bar is full at a hundred hours, the year without the cupboard.",
        standard="Drawn here, not a part. One hour for a fault mended from the shelf, five for every other. The full bar is the 100 hours without a cupboard.",
        expert="Σ(1 h hit, 5 h miss) against the 100 h baseline."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="logistics-online-inventory", name="Logistics Online Inventory Solution", tagline="A Dell service that keeps spare parts on the customer's own site",
    height=60, left_caption="Your building", right_caption="On the web, and at Dell",
    kind_labels={"server": "servers", "cupboard": "spare parts on site", "scanner": "scanner", "inventory": "the list", "van": "delivery", "depot": "Dell's own stock",
                 "ledger": "a count, not a thing"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When a part in a server breaks, the new part is what takes the time. This Dell service puts spare parts into a cupboard in the customer's own building. A person takes one out, holds a "
               "scanner to it and puts it in. The scan tells Dell to send another for the cupboard. So the server is back within the hour, and it is the cupboard that waits for the van. It works "
               "only while people scan, and while the parts in the cupboard fit the servers in the room.",
        plain="Spare parts lie in a cupboard at the customer's, and a web page lists them. Take one, scan it, and Dell sends the next. The repair is quick because the waiting comes after it. "
              "A forgotten scan or an old list spoils that without anybody seeing it.",
        standard="The Logistics Online Inventory Solution, LOIS for short, puts spare parts on the customer's site and lists them on a web page. A part is scanned out and fitted, the broken "
                 "one goes back, and Dell refills the shelf by itself. The delivery is no faster. It comes after the repair and no longer before it. That holds while each part is scanned and the "
                 "list still matches the servers.",
        technical="Customer-site depot with cloud inventory. Scan-out triggers replenishment, scan-in closes it. Repair time falls to fitting time for stocked parts. Two decay modes: "
                  "unscanned picks and a stock list that outlives the fleet.",
        expert="LOIS: on-site spares, scan-driven auto-replenishment. Moves parts lead time out of MTTR. Degrades with scan misses and fleet refresh."),
    stats=[Stat(label="What it is", value="A service, with a web page"), Stat(label="Where the parts are", value="Wherever the customer chooses"),
           Stat(label="Who fits the part", value="The customer"), Stat(label="Who refills", value="Dell, after a scan"),
           Stat(label="Price and owner of the parts", value="Not in the data sheet"), Stat(label="Faults and hours here", value="Illustrative")],
)
