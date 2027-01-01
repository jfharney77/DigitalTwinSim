"""Forty broken drives on the left, three roads for them in the middle, and what is at the end of each. Drawn, not photographed."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import ANSWERING, FACTS, FAILED
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("drives", "failed", "Drives that failed", (2, 2, 24, 38), dict(
        novice="One square for each broken drive. Green means that nobody can read it any more, blue that it stays in the building, and orange that it has gone and can still be read.",
        standard=f"{FAILED} failed drives, one square each, coloured by what becomes of the data: green unreadable, blue kept, orange gone and readable.",
        expert="Failed drives by outcome. Green sanitized or encrypted, blue retained, orange exposed."), grid=[5, 8]),
    _r("contract", "paper", "The service, on paper", (2, 44, 24, 10), dict(
        novice="A line on the order for the server. It says that Dell will not ask for broken drives. It has to be there before the first one breaks.",
        standard="Keep Your Hard Drive. It is bought with the server or later, as long as no drive has failed yet. The contract named ProSupport Plus includes it.",
        expert="KYHD entitlement: at point of sale or before first failure; bundled with ProSupport Plus.")),
    _r("wiper", "machine", "Wiping, if it still answers", (36, 2, 24, 11), dict(
        novice="A computer that tells a drive to wipe itself. A drive that no longer listens can't be told anything, so for most broken drives this door is closed.",
        standard="Wiping needs a drive that still takes commands. A dead one can't be wiped by any software.",
        expert="Software sanitization. Needs a responsive drive.")),
    _r("parcel", "road", "The parcel to Dell", (36, 17, 24, 11), dict(
        novice="An ordinary parcel. Whatever is on the drive travels with it, from hand to hand.",
        standard="The return under guarantee. Dell asks for the drive undamaged and charges for one that is missing or broken on purpose.",
        expert="RMA return. Missing or damaged parts are billable.")),
    _r("cupboard", "locker", "Steel cupboard", (36, 32, 24, 22), dict(
        novice="Where the kept drives go. It is a good place only if somebody locks it, counts it and empties it.",
        standard="A locked place in the same building for the kept drives, one square each. Blue is there, orange is on the list and can't be found.",
        expert="Retained media. Blue accounted for, orange missing."), grid=[10, 4]),
    _r("dell", "outside", "What arrives at Dell", (70, 2, 28, 26), dict(
        novice="The drives that came back. Dell wipes those it can use again and crushes the rest. It doesn't promise to do so for any one drive, and it takes no blame for what was on it.",
        standard="Returned drives, green if nobody can read them and orange if somebody could. Dell wipes what it uses again and crushes or shreds the rest, but owes no customer the wiping and takes no liability for the data.",
        expert="Returns: sanitized for reuse or destroyed. No contractual obligation to sanitize, no liability."), grid=[10, 4]),
    _r("list", "paper", "The list", (70, 32, 13, 10), dict(
        novice="A sheet with the number of every drive in the cupboard. Without it nobody would notice that one has gone.",
        standard="An inventory of the kept drives by serial number. Nothing in the service makes one for you.",
        expert="Custody log by serial number. Not part of the service.")),
    _r("keys", "key", "The keys", (85, 32, 13, 10), dict(
        novice="For drives that write in code. The key must be kept on another machine, because a key in the same parcel would open the drive again.",
        standard="Keys for encrypted drives, held on a different system. If the key stays behind, the drive that leaves is unreadable.",
        expert="External key manager or controller-held keys.")),
    _r("hammer", "destroying", "Hammer", (70, 44, 13, 10), dict(
        novice="It would settle the matter in a second. A drive that has to go back mustn't be harmed, though. Only a drive that you may keep is yours to break.",
        standard="Physical destruction. It isn't allowed for a drive that goes back, and it is up to you for one that stays.",
        expert="Destruction by the customer: retained drives only.")),
    _r("shredder", "destroying", "Destroyed for good", (85, 44, 13, 10), dict(
        novice="How many of the kept drives have really been destroyed. It stays at nought until somebody does it or pays a firm to do it.",
        standard="Kept drives that have been shredded. The service doesn't include this, and Dell's contract calls it the customer's job.",
        expert="Certified destruction, arranged by the customer.")),
]

ANATOMY = IdeaAnatomy(
    id="kyhd", name="Keep Your Hard Drive", tagline="A service that leaves broken drives with their owner",
    height=56, left_caption="In your server room", right_caption="What becomes of the drives",
    kind_labels={"failed": "broken drives", "paper": "papers", "machine": "wiping", "road": "the way back", "locker": "cupboard", "outside": "at Dell", "key": "keys", "destroying": "destroying"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When a drive in a server breaks, Dell sends a new one and takes the old one back. The trouble is what is on the old one. A drive that works could be wiped first. A broken one often doesn't listen any more, although "
               "everything on it may be in good order. Smashing it isn't allowed either, because Dell wants it back undamaged. For a fee that is paid beforehand, the broken drive stays with you. From then on it is also "
               "you who must lock it away and destroy it.",
        plain="Broken drives normally go back to Dell, and many of them can't be wiped first because they no longer work. With this paid service they stay with you. You then have to guard them and destroy them yourself.",
        standard="Keep Your Hard Drive is a service that Dell sells with its servers and storage. Without it, a failed drive goes back under guarantee, undamaged, and a dead drive can't be wiped before it leaves. With it, the drive stays "
                 "and the replacement comes at no extra cost. It has to be bought before the first failure. Drives that encrypt everything, with the key held elsewhere, solve the same problem in another way.",
        technical="Entitlement to retain failed drives after exchange, for the life of the system, sold up to the first failure. It removes the exposure of unresponsive media in the return flow. It moves custody and destruction to the customer. "
                  "Encryption at rest with external keys makes it largely redundant.",
        expert="KYHD: retain failed media, pre-failure purchase only. Custody and destruction are yours. Redundant with SEDs and an external KMS."),
    stats=[Stat(label="What stays", value="failed drives"), Stat(label="Larger version", value="memory, boards, supplies too"), Stat(label="Bought", value="before the first failure"),
           Stat(label="How often", value="every failure, for the life of the product"), Stat(label="Included in", value="ProSupport Plus"), Stat(label="Price", value="not found on Dell's pages"),
           Stat(label="In this story", value=f"{FAILED} failures, {ANSWERING} drives still answer")],
)
