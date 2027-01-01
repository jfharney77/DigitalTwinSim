"""The road along the top, the seals in the middle, and what somebody knows at the bottom.

Yellow is a seal that is whole, orange one that was broken, dark one that is
missing. Below, green is a pallet somebody can vouch for. The drawing is made up
for this twin.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("factory", "facility", "Factory", (2, 2, 14, 10), dict(
        novice="Where the PCs are built and packed. What happens to a PC before it is packed is not something a seal can tell.",
        standard="Where the PCs are built. Seals say nothing about what happened before they were put on.", expert="Build site. Out of scope for transit seals.")),
    _r("sealing", "seal", "Seals go on", (22.5, 2, 14, 10), dict(
        novice="The place where Dell puts the strips on, before the pallets set off on the last part of the road.",
        standard="Tape on the boxes and seals on the pallets. Dell adds the pallet seals before the shipment to its final destination.", expert="Seal application, ahead of the final leg.")),
    _r("port", "station", "Port and halls", (43, 2, 14, 10), dict(
        novice="Places where the pallets stand for hours or days among other goods.", standard="Stops on the way. Drawn as an example, since every delivery takes its own road.",
        expert="Transshipment. Example route.")),
    _r("customs", "station", "Customs", (63.5, 2, 14, 10), dict(
        novice="A border where an officer may open a pallet, and is allowed to. The strip is broken afterward, just as if a thief had done it.",
        standard="An officer may open a pallet lawfully. The seal then reads broken, the same as after a theft.", expert="Lawful opening: a false positive the seal cannot tell apart.")),
    _r("door", "door-step", "Your door", (84, 2, 14, 10), dict(
        novice="Where the delivery arrives. This is the one moment when somebody can look at the strips. After unpacking they are in the bin.",
        standard="Point of delivery, and the only moment at which the seals can be read.", expert="Receiving. The inspection window.")),
    _r("pallets", "seal", "The 10 pallets and their seals", (54, 18, 44, 22), dict(
        novice="One square for each pallet. Yellow means that the strip around it is whole. Orange means that it was cut. A dark square has no strip, because none was ordered or because it has been thrown away.",
        standard="A square for each pallet's outer seal: yellow whole, orange broken, dark missing. A broken one never turns yellow again.", expert="Pallet seals: intact, breached, absent."), grid=[5, 2]),
    _r("boxes", "seal", "The 50 boxes on one pallet", (2, 18, 46, 22), dict(
        novice="One pallet, looked at more closely. Fifty boxes with a PC in each, and a strip of tape over each lid.",
        standard="The boxes of a single pallet, each with its own tape. They matter when the seal around them is broken.", expert="Carton tape, one pallet's worth: the inner layer."), grid=[10, 5]),
    _r("checker", "person", "Somebody who looks", (54, 46, 20, 10), dict(
        novice="A person at the door with a list of what the strips should look like. This isn't part of what Dell sells. Without this person the strips are worth nothing.",
        standard="A person on your side, with a list. Not a part of the product, and the part that makes it work.", expert="Receiving inspection. Customer-side control.")),
    _r("phone", "phone", "Your phone", (78, 46, 20, 10), dict(
        novice="It stays silent. A cut strip sends no message, neither to you nor to Dell. The phone is drawn here to show that nothing is joined to it.",
        standard="Drawn here because no line ever leads to it. The seals have no electronics and tell nobody that they were broken.", expert="No telemetry, no alert.")),
    _r("known", "ledger", "What you know about the 10 pallets", (2, 46, 46, 10), dict(
        novice="Not a thing at the door. One square for each pallet: green when somebody looked and it is in order, orange when it is an open question, dark when nobody can say.",
        standard="Drawn here, not a part. Knowledge, and not seals: green in order, orange an open question, dark unknown.", expert="Assurance state per pallet."), grid=[10, 1]),
]

ANATOMY = IdeaAnatomy(
    id="safesupply-chain", name="Dell SafeSupply Chain", tagline="Seals for a delivery of PCs that show whether it was opened on the way",
    height=58, left_caption="One pallet, looked at closely", right_caption="The delivery at your door",
    kind_labels={"facility": "factory", "seal": "seals", "station": "stops on the road", "door-step": "where it arrives", "person": "a person", "phone": "not connected",
                 "ledger": "what is known, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When a company buys PCs, they spend days on trucks and in halls. Somebody could open a box there and change what is inside. For a fee, Dell puts a tape on each box and a strip around each "
               "pallet that can't be taken off without leaving a mark. They don't keep anybody out. They remember that somebody was there. They don't say who it was, and they don't call you. So they are "
               "worth something on one condition: a person has to look at them before the boxes are unpacked.",
        plain="Dell can put special tape on PC boxes and a strip around each pallet. If somebody opens them on the way, you can see it. Nothing is locked and nobody is warned. A person at your door has to look, "
              "and has to do it before the unpacking.",
        standard="SafeSupply Chain is a set of paid extras for business PCs in North America. This twin is about its seals: tamper-evident tape on each box and a tamper-evident seal on each pallet. They stop "
                 "nobody and report to nobody. Their use lies in being looked at on arrival. Because one sits inside the other, a broken pallet can be cleared by looking at its 50 boxes and not at all 500.",
        technical="Tamper-evident carton tape and pallet seals, applied before final shipment. No lock, no serial number mentioned in the data sheet, no telemetry. Two nested layers cut inspection from 500 checks "
                  "to 10 + 50 per breached pallet. Assurance collapses to zero for whatever is unpacked uninspected.",
        expert="Nested tamper evidence, NA only, point-of-sale add-on. Assurance = seal × receiving inspection. Complements SCV; doesn't replace it."),
    stats=[Stat(label="On each box", value="Tape that shows tampering"), Stat(label="On each pallet", value="A seal, before the last leg"),
           Stat(label="Where it is sold", value="North America"), Stat(label="How to buy it", value="Extra, with the PCs"), Stat(label="Warns anybody", value="No"),
           Stat(label="Price", value="Not in the data sheet")],
)
