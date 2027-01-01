"""The front of a server with 24 slots, three ways for the air, and the fans that pull it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SLOTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("grille", "front", "The grille, always open", (2, 2, 34, 9), dict(
        novice="A strip with many small holes at the front of the server. Air can always come in here, whatever is in the slots.",
        standard="Stands for the openings at the front that are always there. In this model it lets through as much air as eight drives.",
        expert="Fixed inlet area beside the bays. Assumed conductance: 8 drives.")),
    _r("slots", "front", "24 drive slots, seen from the front", (2, 15, 34, 37), dict(
        novice="The 24 places for drives, side by side. Yellow is a drive, and a little air gets past it. Grey is a blank, a plastic frame that closes the place. Orange is open, and the air goes straight through.",
        standard="The 24 drive slots. Yellow holds a drive, grey a blank, and orange is open. In this model an open slot lets through four times as much air as one with a drive in it.",
        expert="24 front bays: drive, blank, open. Assumed conductance 1, 0, 4."), grid=[SLOTS, 1]),
    _r("air-grille", "way", "Through the grille", (43, 2, 20, 9), dict(
        novice="The part of the air that comes in by the grille. It doesn't pass the drives.",
        standard="Drawn here, not a part: the share of the air that comes in by the grille and cools no drive.",
        expert="Share of flow through the fixed inlet."), gauge="right"),
    _r("air-drives", "way", "Past the drives", (43, 15, 20, 16), dict(
        novice="The part of the air that squeezes past the drives and carries off their heat. This is what the fans are there for.",
        standard="The share of the air that passes the drives and takes their heat along.",
        expert="Useful share of flow."), gauge="right"),
    _r("air-holes", "way", "Through open slots", (43, 35, 20, 17), dict(
        novice="The part of the air that runs through empty holes. It cools nothing, and the fans have to move it all the same.",
        standard="The share that runs through open slots. It cools no drive, and it is taken away from the air that would.",
        expert="Bypass flow."), gauge="right"),
    _r("fans", "pull", "Fans", (69, 2, 12, 50), dict(
        novice="The fans behind the front. They pull at everything alike and can't choose by which way the air comes. They turn faster when something in the server gets warm.",
        standard="The fans behind the drives. They pull at all the openings alike. When the server finds that something is getting warm, it lets them turn faster.",
        expert="System fans under thermal control. They set the total flow, not the split.")),
    _r("each-drive", "gauge", "Air for each drive", (85, 2, 13, 17), dict(
        novice="How much air one single drive gets. Green means at least as much as in a full server. Orange means less.",
        standard="Drawn here as a gauge: the air for one drive, in hundredths of what the fans move at normal speed. Green is at least the 3.1 parts of a full server.",
        expert="Flow per drive at nominal total flow. Threshold: the full-server value."), gauge="up"),
    _r("fan-power", "gauge", "Power for the fans", (85, 22, 13, 12), dict(
        novice="How much power the fans take. Twice as fast takes about eight times as much. You can hear it as well.",
        standard="The power the fans take. It follows the cube of their speed, so twice as fast is about eight times.",
        expert="Fan power, cubic in RPM.")),
    _r("shelf", "shelf", "On the shelf", (85, 37, 13, 15), dict(
        novice="A shelf beside the server. This is where the blanks end up when somebody puts in a drive or has been looking for something, and where they are forgotten.",
        standard="The place beside the server where blanks are put down and forgotten. Keep them: the next empty slot needs one of the same generation.",
        expert="Spare blanks. Same generation only."), grid=[4, 4]),
]

ANATOMY = IdeaAnatomy(
    id="drive-blank", name="PowerEdge drive blank", tagline="A plastic frame that closes an empty drive slot",
    height=54, left_caption="Cool air from the room", right_caption="Toward the back of the server",
    kind_labels={"front": "the server's front", "way": "ways of the air, not parts", "pull": "fans", "gauge": "readings", "shelf": "shelf beside the server"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In many servers half of the places for drives are empty. There sit frames of plastic that look like drives, and they have a job. Behind them are fans that pull air through the front to cool the drives. Air takes the "
               "easiest way, and an open hole is much easier than the narrow gap beside a drive. If the plastic is missing, most of the air runs through the holes and the drives get little of it. The amounts on this page are a "
               "simple model. Dell's rule is real: every empty slot has to be closed.",
        plain="An empty drive slot in a server has to be closed with a plastic frame. If it stays open, the air takes that way and the drives beside it get too little. The amounts here are a model, the rule is Dell's.",
        standard="A drive blank fills an empty drive slot of a PowerEdge server. Dell asks for one in every empty slot, for the sake of cooling. This twin shows why with a simple model: one open slot is assumed to pass as much air as four "
                 "drives, and the fans to move the same amount of air through any front. With 16 blanks missing, eight drives get a fifth of their air, and turning the fans twice as fast makes up for less than half.",
        technical="Parallel flow paths with assumed relative conductances (drive 1, open bay 4, grille 8, blank 0) and constant total flow. Result for 8 of 24 drives: 50% past the drives with blanks, 10% without. Fan power goes "
                  "with the cube of speed.",
        expert="Bypass flow through open bays starves the populated ones. Model values are assumed; Dell's requirement to fill every bay isn't."),
    stats=[Stat(label="Needed in", value="every empty drive slot"), Stat(label="Connected to the server", value="not at all"), Stat(label="Older generations", value="may not be mixed in (T550)"),
           Stat(label="Also keeps back", value="noise and radio noise"), Stat(label="Air through an open slot", value="4 times a drive's, assumed"), Stat(label="Fans twice as fast", value="about 8 times the power")],
)
